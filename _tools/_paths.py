#!/usr/bin/env python3
"""Shared path resolver for Seraph's two-tier split (code_root vs. data_root).

Public code (`_tools/`, `_shared/`, `_templates/`, `_meta/`, `commons/`) lives in `code_root`.
Private user data (`USER.md`, `life/`, `docs/`, `plans/`, `now.md`, `_archive/`) lives in
`data_root`, resolved in order:
  1. Explicit `--data-dir` CLI argument
  2. `SERAPH_DATA_DIR` environment variable
  3. First non-comment line in `<code_root>/.seraph-data`
  4. `code_root` itself, if it already holds `USER.md` (a workspace set up in place)
  5. Default: `~/.seraph`, a hidden folder that survives plugin updates and fresh clones

Standard library only.
"""
import os
from pathlib import Path

DEFAULT_DATA_DIR = "~/.seraph"


def resolve_roots(explicit_code=None, explicit_data=None):
    code_root = Path(explicit_code).expanduser().resolve() if explicit_code else Path(__file__).resolve().parent.parent
    if explicit_data:
        data_root = Path(explicit_data).expanduser().resolve()
        return code_root, data_root
    env_dir = os.environ.get("SERAPH_DATA_DIR", "").strip()
    if env_dir:
        return code_root, Path(env_dir).expanduser().resolve()
    pointer = code_root / ".seraph-data"
    if pointer.is_file():
        for raw in pointer.read_text(encoding="utf-8-sig", errors="replace").splitlines():
            line = raw.strip()
            if line and not line.startswith("#"):
                p = Path(line).expanduser()
                return code_root, (p if p.is_absolute() else (code_root / p)).resolve()
    if (code_root / "USER.md").is_file():
        return code_root, code_root
    return code_root, Path(DEFAULT_DATA_DIR).expanduser().resolve()


def find_keep_out(code_root, data_root):
    for candidate in (
        data_root / "keep-out.txt",
        data_root / "commons" / "_meta" / "keep-out.txt",
        code_root / "commons" / "_meta" / "keep-out.txt",
    ):
        if candidate.is_file():
            return candidate
    return None
