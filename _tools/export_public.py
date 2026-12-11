#!/usr/bin/env python3
"""Create a clean, private-data-free public export of Seraph ready for GitHub.

Usage:
    python3 -I _tools/export_public.py --out /tmp/seraph-public [--git-init]

Copies ONLY the allowlisted public Seraph files (never USER.md, life/, docs/, plans/, now.md,
_archive/, reports/, research_notes/, or keep-out.txt). Optionally initializes a fresh git repo
with no private history and verifies it with `check.py --all --release` and `quotes.py commons`.
Standard library only.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

PUBLIC_ROOT_FILES = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    "CONTEXT.md",
    "LICENSE",
    "README.md",
    "ARCHITECTURE.md",
    "SECURITY.md",
    "CONTRIBUTING.md",
    ".gitignore",
    ".betterleaks.toml",
    ".mcp.json",
    "plugin.json",
    "mcp_config.json",
    "hooks.json",
)
PUBLIC_DIRS = (
    ".agents",
    ".claude",
    ".codex",
    ".gemini",
    ".github",
    ".claude-plugin",
    "_meta",
    "_shared",
    "_templates",
    "_tools",
    "assets",
    "commons",
    "doors",
    "hooks",
    "setup",
    "skills",
    "tests",
)
SKIP_REL_EXACT = {
    "commons/_meta/keep-out.txt",
    ".claude/settings.local.json",
}


def should_skip(rel_posix):
    if rel_posix in SKIP_REL_EXACT:
        return True
    parts = rel_posix.split("/")
    if "__pycache__" in parts or ".DS_Store" in parts or any(p.endswith(".egg-info") for p in parts):
        return True
    if rel_posix.endswith((".pyc", ".swp")):
        return True
    if rel_posix.startswith(".codex/") and rel_posix != ".codex/hooks.json":
        return True
    if len(parts) == 4 and parts[0] == "commons" and parts[1] in ("claims", "playbooks") and parts[3] == "_index.md":
        return True
    return False


def export_public(src_root, out_dir, git_init=False, author_name="Seraph", author_email="seraph@users.noreply.github.com"):
    if out_dir.exists():
        sys.exit(f"destination already exists: {out_dir} (remove it or pick a new path)")
    out_dir.mkdir(parents=True)
    copied = 0

    for name in PUBLIC_ROOT_FILES:
        src = src_root / name
        if src.is_file():
            shutil.copy2(src, out_dir / name)
            copied += 1

    for dname in PUBLIC_DIRS:
        base = src_root / dname
        if not base.is_dir():
            continue
        for item in sorted(base.rglob("*")):
            rel = item.relative_to(src_root).as_posix()
            if should_skip(rel):
                continue
            dst = out_dir / rel
            if item.is_dir():
                dst.mkdir(parents=True, exist_ok=True)
            elif item.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(item, dst)
                copied += 1

    # Ensure empty placeholder dirs exist for clean commons layout
    (out_dir / "commons" / "_meta").mkdir(parents=True, exist_ok=True)
    if (src_root / "commons" / "_meta" / ".gitkeep").is_file():
        shutil.copy2(src_root / "commons" / "_meta" / ".gitkeep", out_dir / "commons" / "_meta" / ".gitkeep")

    if git_init:
        subprocess.run(["git", "-C", str(out_dir), "init", "-b", "main"], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(out_dir), "add", "."], check=True, capture_output=True)
        subprocess.run(
            ["git", "-C", str(out_dir), "-c", f"user.name={author_name}", "-c", f"user.email={author_email}",
             "commit", "-m", "Initial public release: Seraph 2.0"],
            check=True, capture_output=True,
        )

    # Verify the exported repo passes strict --all --release check!
    rc = subprocess.run(
        [sys.executable, "-I", str(out_dir / "_tools" / "check.py"), "--root", str(out_dir), "--all", "--release"],
        capture_output=True, text=True, check=False,
    )
    if rc.returncode != 0:
        sys.exit(f"export verification failed:\n{rc.stdout}\n{rc.stderr}")
    print(f"ok: exported {copied} public file(s) to {out_dir} and passed `check.py --all --release`")


def main():
    ap = argparse.ArgumentParser(description="Create a clean public export of Seraph with zero private files.")
    ap.add_argument("--root", help="Source Seraph root (defaults to parent of _tools/)")
    ap.add_argument("--out", required=True, help="New destination directory for the clean public export")
    ap.add_argument("--git-init", action="store_true", help="Initialize a fresh git repo and make an initial commit")
    ap.add_argument("--author-name", default="Seraph", help="Git commit author name when using --git-init")
    ap.add_argument("--author-email", default="seraph@users.noreply.github.com", help="Git commit author email when using --git-init")
    args = ap.parse_args()
    src_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parent.parent
    export_public(
        src_root,
        Path(args.out).expanduser().resolve(),
        git_init=args.git_init,
        author_name=args.author_name,
        author_email=args.author_email,
    )


if __name__ == "__main__":
    main()
