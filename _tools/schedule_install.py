#!/usr/bin/env python3
"""Generate (and optionally install) a zero-token OS timer for `_tools/now.py --notify`.

Usage:
    python3 -I _tools/schedule_install.py --notify https://ntfy.sh/your-topic [--kind systemd|cron|launchd] [--hour 8] [--minute 30] [--apply]

Defaults to dry-run (prints the generated unit/crontab/plist). Pass --apply to write systemd/launchd
files or print the exact crontab install command. Standard library only.
"""
import argparse
import platform
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import resolve_roots  # noqa: E402


def build_command(code_root, data_root, notify_url, ics_path=""):
    parts = [
        sys.executable, "-I", str(code_root / "_tools" / "now.py"),
        str(code_root), "--data-dir", str(data_root), "--notify", notify_url,
    ]
    if ics_path:
        parts += ["--ics", str(Path(ics_path).expanduser().resolve())]
    return parts


def render_systemd(cmd_parts, hour, minute):
    exec_start = " ".join(shlex.quote(p) for p in cmd_parts)
    service = (
        "[Unit]\n"
        "Description=Seraph zero-token deadline check and reminder\n\n"
        "[Service]\n"
        "Type=oneshot\n"
        f"ExecStart={exec_start}\n"
    )
    timer = (
        "[Unit]\n"
        "Description=Run Seraph deadline check daily\n\n"
        "[Timer]\n"
        f"OnCalendar=*-*-* {hour:02d}:{minute:02d}:00\n"
        "Persistent=true\n\n"
        "[Install]\n"
        "WantedBy=timers.target\n"
    )
    return service, timer


def render_cron(cmd_parts, hour, minute):
    cmd = " ".join(shlex.quote(p) for p in cmd_parts)
    return f"{minute} {hour} * * * {cmd}\n"


def render_launchd(cmd_parts, hour, minute):
    args_xml = "\n".join(f"    <string>{p}</string>" for p in cmd_parts)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">\n'
        '<plist version="1.0">\n'
        "<dict>\n"
        "  <key>Label</key>\n"
        "  <string>local.seraph.now</string>\n"
        "  <key>ProgramArguments</key>\n"
        "  <array>\n"
        f"{args_xml}\n"
        "  </array>\n"
        "  <key>StartCalendarInterval</key>\n"
        "  <dict>\n"
        f"    <key>Hour</key><integer>{hour}</integer>\n"
        f"    <key>Minute</key><integer>{minute}</integer>\n"
        "  </dict>\n"
        "</dict>\n"
        "</plist>\n"
    )


def default_kind():
    sys_name = platform.system().lower()
    if sys_name == "darwin":
        return "launchd"
    if sys_name == "linux":
        return "systemd"
    return "cron"


def main():
    ap = argparse.ArgumentParser(description="Generate a zero-token OS schedule for Seraph now.py --notify.")
    ap.add_argument("--root", help="Seraph code root")
    ap.add_argument("--data-dir", help="Private data folder (overrides SERAPH_DATA_DIR / .seraph-data)")
    ap.add_argument("--notify", required=True, help="ntfy topic URL for zero-token reminders")
    ap.add_argument("--ics", default="", help="Optional .ics output path to refresh alongside reminders")
    ap.add_argument("--kind", choices=("systemd", "cron", "launchd"), default=default_kind())
    ap.add_argument("--hour", type=int, default=8, help="Hour (0-23, default 8)")
    ap.add_argument("--minute", type=int, default=30, help="Minute (0-59, default 30)")
    ap.add_argument("--apply", action="store_true", help="Write unit/plist files to user config directory")
    args = ap.parse_args()

    if not (0 <= args.hour <= 23 and 0 <= args.minute <= 59):
        sys.exit("invalid --hour or --minute")

    code_root, data_root = resolve_roots(args.root, args.data_dir)
    cmd_parts = build_command(code_root, data_root, args.notify, ics_path=args.ics)

    if args.kind == "systemd":
        service, timer = render_systemd(cmd_parts, args.hour, args.minute)
        if args.apply:
            unit_dir = Path.home() / ".config" / "systemd" / "user"
            unit_dir.mkdir(parents=True, exist_ok=True)
            (unit_dir / "seraph-now.service").write_text(service, encoding="utf-8")
            (unit_dir / "seraph-now.timer").write_text(timer, encoding="utf-8")
            print(f"wrote units to {unit_dir}\nEnable with: systemctl --user daemon-reload && systemctl --user enable --now seraph-now.timer")
        else:
            print("# ~/.config/systemd/user/seraph-now.service\n" + service)
            print("# ~/.config/systemd/user/seraph-now.timer\n" + timer)
    elif args.kind == "launchd":
        plist = render_launchd(cmd_parts, args.hour, args.minute)
        if args.apply:
            dst = Path.home() / "Library" / "LaunchAgents" / "local.seraph.now.plist"
            dst.parent.mkdir(parents=True, exist_ok=True)
            dst.write_text(plist, encoding="utf-8")
            print(f"wrote {dst}\nLoad with: launchctl load -w {dst}")
        else:
            print("# ~/Library/LaunchAgents/local.seraph.now.plist\n" + plist)
    else:
        line = render_cron(cmd_parts, args.hour, args.minute)
        print("# Add to your crontab (`crontab -e`):\n" + line, end="")


if __name__ == "__main__":
    main()
