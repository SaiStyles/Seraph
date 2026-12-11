#!/usr/bin/env python3
"""Verify commons/ freshness and (with --refetch) re-fetch live official URLs to catch quote drift.

Usage:
    python3 -I _tools/verify_commons_ci.py [--refetch [--keys K ...]] [--allow-expired] [--warn-days 14] [--report PATH]

--keys limits the live re-fetch to those raw sources (CI passes the ones a pull request changed).
--allow-expired still lists expired claims but does not fail on them (pull requests use it, so an
unrelated change is not blocked by a rule that simply needs re-verifying; the weekly job does fail).

Exits 0 when all claims are fresh and quotes match; exits 1 when expired claims, unreachable
official pages, or broken quotes are detected. Standard library only.
"""
import argparse
import datetime as dt
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check  # noqa: E402
import quotes  # noqa: E402


def parse_raw_url(path):
    raw = path.read_text(encoding="utf-8-sig", errors="replace").replace("\r\n", "\n")
    _, headers = quotes.strip_raw_headers(raw)
    return headers.get("url", ""), headers.get("publisher", ""), quotes.is_user_pasted(headers)


def main():
    ap = argparse.ArgumentParser(description="Check commons expiry and optionally re-fetch live official sources.")
    ap.add_argument("--root", help="Seraph repo root (defaults to parent of _tools/)")
    ap.add_argument("--refetch", action="store_true", help="Re-fetch every official source URL into a scratch copy and re-run quotes.py")
    ap.add_argument("--warn-days", type=int, default=14, help="Warn about claims expiring within N days (default: 14)")
    ap.add_argument("--today", help="Override today's date (YYYY-MM-DD)")
    ap.add_argument("--report", help="Write Markdown summary report to PATH")
    ap.add_argument("--keys", nargs="*", help="With --refetch: only re-fetch these raw source keys (file names without .md)")
    ap.add_argument("--allow-expired", action="store_true", help="Report expired claims without failing on them")
    args = ap.parse_args()

    root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
    warn_cutoff = today + dt.timedelta(days=args.warn_days)

    expired, expiring_soon = [], []
    for claim in sorted((root / "commons" / "claims").glob("*/*.md")):
        if claim.name == "_index.md":
            continue
        front, _ = check.parse_front(claim.read_text(encoding="utf-8-sig", errors="replace"))
        if not front:
            continue
        exp_raw = str(front.get("expires") or "").strip()
        if check.is_valid_iso_date(exp_raw):
            exp_d = dt.date.fromisoformat(exp_raw)
            rel = claim.relative_to(root).as_posix()
            if exp_d < today:
                expired.append((exp_raw, rel))
            elif exp_d <= warn_cutoff:
                expiring_soon.append((exp_raw, rel))

    fetch_failures, quote_drift = [], []
    refetched_ok = 0

    if args.refetch:
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp) / "seraph"
            shutil.copytree(root / "commons", scratch / "commons")
            raw_dir = scratch / "commons" / "sources" / "raw"
            only = set(args.keys) if args.keys is not None else None
            for raw_file in sorted(raw_dir.glob("*.md")):
                if only is not None and raw_file.stem not in only:
                    continue
                url, pub, is_pasted = parse_raw_url(raw_file)
                if is_pasted or not url:
                    continue
                res = subprocess.run(
                    [
                        sys.executable, "-I", str(root / "_tools" / "fetch.py"),
                        url, raw_file.stem, pub, "--force", "--root", str(scratch),
                    ],
                    capture_output=True, text=True, check=False,
                )
                if res.returncode != 0:
                    err = (res.stderr or res.stdout).strip().splitlines()[-1] if (res.stderr or res.stdout).strip() else "fetch error"
                    fetch_failures.append((raw_file.stem, url, err))
                else:
                    refetched_ok += 1
            rq = subprocess.run(
                [sys.executable, "-I", str(root / "_tools" / "quotes.py"), str(scratch / "commons")],
                capture_output=True, text=True, check=False,
            )
            if rq.returncode != 0:
                for line in rq.stdout.splitlines():
                    if line.startswith("  "):
                        quote_drift.append(line.strip())

    lines = [
        f"# Seraph commons verification ({today})",
        "",
        f"- Expired claims: **{len(expired)}**",
        f"- Expiring within {args.warn_days} days: **{len(expiring_soon)}**",
    ]
    if args.refetch:
        lines += [
            f"- Live sources re-fetched cleanly: **{refetched_ok}**",
            f"- Fetch failures: **{len(fetch_failures)}**",
            f"- Quote mismatches after live re-fetch: **{len(quote_drift)}**",
        ]
    if expired:
        lines += ["", "## Expired claims", ""] + [f"- `{d}` `{rel}`" for d, rel in expired]
    if expiring_soon:
        lines += ["", f"## Expiring within {args.warn_days} days", ""] + [f"- `{d}` `{rel}`" for d, rel in expiring_soon]
    if fetch_failures:
        lines += ["", "## Fetch failures", ""] + [f"- `{k}` ({u}): {e}" for k, u, e in fetch_failures]
    if quote_drift:
        lines += ["", "## Quote drift against live official pages", ""] + [f"- {q}" for q in quote_drift]

    report_text = "\n".join(lines) + "\n"
    if args.report:
        Path(args.report).write_text(report_text, encoding="utf-8")
    print(report_text, end="")

    has_issues = bool((expired and not args.allow_expired) or fetch_failures or quote_drift)
    sys.exit(1 if has_issues else 0)


if __name__ == "__main__":
    main()
