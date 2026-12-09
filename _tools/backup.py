#!/usr/bin/env python3
"""Create or verify an encrypted offline backup of your Seraph private life folder using `age`.

Usage:
    python3 -I _tools/backup.py --out ~/Backups/seraph-2026-12-09.tar.age -r <primary-key> -r <recovery-key>
    python3 -I _tools/backup.py --verify ~/Backups/seraph-2026-12-09.tar.age -i ~/.config/age/key.txt
    python3 -I _tools/backup.py --out /tmp/test.tar.age -r age1... -r age1... --dry-run

Requires the external `age` binary (https://github.com/FiloSottile/age, BSD-3) for live encryption/
decryption. Encrypts a tarball so filenames (such as `life/people/<name>.md`) stay completely hidden.
Encourages 2+ independent recipients (daily key + offline recovery key) to prevent permanent lockout.
Standard library only.
"""
import argparse
import datetime as dt
import io
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _paths import resolve_roots  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

PRIVATE_ITEMS = (
    "USER.md",
    "life",
    "docs",
    "plans",
    "now.md",
    "_archive",
    "keep-out.txt",
)


def collect_private_paths(data_root, code_root):
    items = []
    for name in PRIVATE_ITEMS:
        p = data_root / name
        if p.exists():
            items.append((p, name))
    ko = code_root / "commons" / "_meta" / "keep-out.txt"
    if ko.is_file() and not (data_root / "keep-out.txt").is_file():
        items.append((ko, "commons/_meta/keep-out.txt"))
    return items


def build_tar_bytes(items):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for path, arcname in items:
            tf.add(path, arcname=arcname)
    return buf.getvalue()


def verify_backup(archive_path, identity_path):
    age_bin = shutil.which("age")
    if not age_bin:
        sys.exit("`age` binary not found in PATH. Install age (https://github.com/FiloSottile/age) first.")
    cmd = [age_bin, "-d", "-i", str(identity_path), str(archive_path)]
    res = subprocess.run(cmd, capture_output=True, check=False)
    if res.returncode != 0:
        sys.exit(f"backup decrypt failed: {res.stderr.decode('utf-8', 'replace').strip()}")
    try:
        with tarfile.open(fileobj=io.BytesIO(res.stdout), mode="r:gz") as tf:
            names = tf.getnames()
    except tarfile.TarError as e:
        sys.exit(f"decrypted archive is not a valid gzip tarball: {e}")
    print(f"ok: verified {archive_path} ({len(names)} archived entries)")
    return 0


def main():
    ap = argparse.ArgumentParser(description="Encrypted tar|age backup and restore verification for Seraph.")
    ap.add_argument("--root", help="Seraph code root (defaults to parent of _tools/)")
    ap.add_argument("--data-dir", help="Private data folder (overrides SERAPH_DATA_DIR / .seraph-data)")
    ap.add_argument("--out", help="Output .tar.age archive path")
    ap.add_argument("-r", "--recipient", action="append", default=[], help="age public key recipient (pass 2+ for recovery safety)")
    ap.add_argument("--allow-single-recipient", action="store_true", help="Allow encrypting to only one recipient")
    ap.add_argument("--verify", help="Verify an existing .tar.age backup can be decrypted and read")
    ap.add_argument("-i", "--identity", help="age identity/key file for --verify")
    ap.add_argument("--dry-run", action="store_true", help="Show what would be archived and the age command without running age")
    args = ap.parse_args()

    if args.verify:
        if not args.identity:
            sys.exit("--verify requires -i / --identity <key-file>")
        sys.exit(verify_backup(Path(args.verify), Path(args.identity)))

    code_root, data_root = resolve_roots(args.root, args.data_dir)
    items = collect_private_paths(data_root, code_root)
    if not items:
        sys.exit(f"no private Seraph files found in {data_root}")

    if not args.recipient:
        sys.exit("pass at least one -r/--recipient age public key (recommended: 2 recipients — daily key + offline recovery key)")
    if len(args.recipient) < 2 and not args.allow_single_recipient:
        sys.exit(
            "anti-lockout guard: pass 2+ -r/--recipient keys (daily key + offline recovery key), "
            "or pass --allow-single-recipient explicitly"
        )

    out_path = Path(args.out) if args.out else Path(f"seraph-backup-{dt.date.today().isoformat()}.tar.age")
    tar_bytes = build_tar_bytes(items)

    age_cmd = ["age", "-e"]
    for rec in args.recipient:
        age_cmd += ["-r", rec]
    age_cmd += ["-o", str(out_path)]

    if args.dry_run:
        included = ", ".join(arc for _, arc in items)
        print(f"dry-run: would archive [{included}] ({len(tar_bytes)} bytes gzipped) via: {' '.join(age_cmd)}")
        return

    age_bin = shutil.which("age")
    if not age_bin:
        sys.exit("`age` binary not found in PATH. Install age (https://github.com/FiloSottile/age) first.")
    age_cmd[0] = age_bin
    out_path.parent.mkdir(parents=True, exist_ok=True)
    res = subprocess.run(age_cmd, input=tar_bytes, capture_output=True, check=False)
    if res.returncode != 0:
        sys.exit(f"age encryption failed: {res.stderr.decode('utf-8', 'replace').strip()}")
    print(f"wrote {out_path} ({out_path.stat().st_size} bytes, {len(args.recipient)} recipient(s))")


if __name__ == "__main__":
    main()
