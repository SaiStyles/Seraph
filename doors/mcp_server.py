#!/usr/bin/env python3
"""Door 2 & shared tool layer: stdio-only MCP server for Seraph (official MCP Python SDK v2).

Exposes 7 Seraph-specific tools with:
  - Strict realpath component containment (mitigates symlink & prefix-match escapes)
  - Two-tier SERAPH_DATA_DIR separation (private cards vs. public commons)
  - Server-side R-PRIV-03 refusal of raw IDs/secrets on write
  - Server-side stage-gate enforcement (`advance_stage` refuses if prior check.md != pass)

Run (after `pip install -e "./doors[mcp]"`):
    python3 doors/mcp_server.py [--root DIR] [--data-dir DIR]

Core `SeraphEngine` class is 100% Python stdlib so it can be unit-tested without optional deps.
"""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parent.parent / "_tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

from _paths import resolve_roots  # noqa: E402
import check as seraph_check  # noqa: E402

ALLOWED_PRIVATE_TOP = {"USER.md", "life", "docs", "plans", "now.md"}
ALLOWED_PUBLIC_TOP = {"commons"}
VALID_PLAN_STATUSES = ("intake", "researching", "verifying", "planning", "active", "done")


class SeraphSecurityError(ValueError):
    """Raised when a path escape, raw secret write, or stage-gate violation is attempted."""


class SeraphEngine:
    """Pure-stdlib core backing all MCP tools (and directly testable without the mcp package)."""

    def __init__(self, code_root=None, data_root=None):
        self.code_root, self.data_root = resolve_roots(code_root, data_root)

    def _safe_resolve(self, rel_path, write=False):
        if not rel_path or not isinstance(rel_path, str):
            raise SeraphSecurityError("empty path")
        norm = rel_path.replace("\\", "/").lstrip("/")
        parts = [p for p in norm.split("/") if p]
        if not parts or any(p in (".", "..") for p in parts) or rel_path.startswith(("/", "~")):
            raise SeraphSecurityError(f"path must be workspace-relative without '..': {rel_path}")
        top = parts[0]
        if top in ALLOWED_PRIVATE_TOP:
            base = self.data_root
        elif top in ALLOWED_PUBLIC_TOP:
            base = self.code_root
            if len(parts) > 1 and parts[1] == "_meta":
                raise SeraphSecurityError("access to commons/_meta/ is denied")
        else:
            raise SeraphSecurityError(f"path outside allowed Seraph folders: {rel_path}")

        base_real = Path(os.path.realpath(base))
        candidate = base / Path(*parts)
        # Resolve parent for new files so symlinked parents cannot escape base_real
        if candidate.exists() or candidate.is_symlink():
            target_real = Path(os.path.realpath(candidate))
        else:
            parent_real = Path(os.path.realpath(candidate.parent))
            target_real = parent_real / candidate.name
        try:
            resolved_rel = target_real.relative_to(base_real).as_posix()
        except ValueError as exc:
            raise SeraphSecurityError(f"symlink or path escape blocked: {rel_path}") from exc

        rel_norm = "/".join(parts)
        resolved_parts_low = [p.lower() for p in resolved_rel.split("/") if p]
        req_parts_low = [p.lower() for p in parts]
        if (len(req_parts_low) > 1 and req_parts_low[0] == "commons" and req_parts_low[1] == "_meta") or (
            len(resolved_parts_low) > 1 and resolved_parts_low[0] == "commons" and resolved_parts_low[1] == "_meta"
        ):
            raise SeraphSecurityError("access to commons/_meta/ is denied")
        if write:
            if (len(req_parts_low) >= 3 and req_parts_low[:3] == ["commons", "sources", "raw"]) or (
                len(resolved_parts_low) >= 3 and resolved_parts_low[:3] == ["commons", "sources", "raw"]
            ):
                raise SeraphSecurityError("raw sources must be fetched via fetch_source, not write_card")
            if seraph_check.is_generated_path(rel_norm.lower()) or seraph_check.is_generated_path(resolved_rel.lower()):
                raise SeraphSecurityError(f"[R-GEN-01] cannot write generated file `{resolved_rel}`; run seraph_now instead")
        return target_real, rel_norm

    def now(self, days=30, today=""):
        cmd = [
            sys.executable, "-I", str(self.code_root / "_tools" / "now.py"),
            str(self.code_root), "--data-dir", str(self.data_root), "--days", str(int(days)),
        ]
        if today:
            cmd += ["--today", str(today)]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(res.stderr.strip() or res.stdout.strip() or "now.py failed")
        now_md = self.data_root / "now.md"
        return now_md.read_text(encoding="utf-8-sig") if now_md.is_file() else res.stdout

    def list_plans(self):
        plans_dir = self.data_root / "plans"
        if not plans_dir.is_dir():
            return []
        rows = []
        for ctx in sorted(plans_dir.glob("*/CONTEXT.md")):
            front, _ = seraph_check.parse_front(ctx.read_text(encoding="utf-8-sig", errors="replace"))
            front = front or {}
            rows.append({
                "slug": ctx.parent.name,
                "title": str(front.get("title") or ctx.parent.name),
                "status": str(front.get("status") or ""),
                "opened": str(front.get("opened") or ""),
                "where": seraph_check.as_list(front.get("where")),
            })
        return rows

    def read_card(self, rel_path):
        target, _ = self._safe_resolve(rel_path, write=False)
        if not target.is_file():
            raise FileNotFoundError(f"card not found: {rel_path}")
        return target.read_text(encoding="utf-8-sig")

    def write_card(self, rel_path, content):
        target, rel_norm = self._safe_resolve(rel_path, write=True)
        if re.match(r"^plans/[^/]+/CONTEXT\.md$", rel_norm, re.I):
            new_front, _ = seraph_check.parse_front(content)
            new_st = str((new_front or {}).get("status", "")).strip().lower()
            if target.is_file():
                old_front, _ = seraph_check.parse_front(target.read_text(encoding="utf-8-sig", errors="replace"))
                old_st = str((old_front or {}).get("status", "")).strip().lower()
                if old_st:
                    if new_st != old_st:
                        raise SeraphSecurityError(
                            f"cannot change or drop plan status `{old_st}` -> `{new_st or '(missing)'}` via write_card; use advance_stage"
                        )
                elif new_st and new_st != "intake":
                    raise SeraphSecurityError(
                        f"cannot set plan status `{new_st}` via write_card; use advance_stage"
                    )
            elif new_st and new_st != "intake":
                raise SeraphSecurityError(
                    f"new plan must start at `status: intake`, not `{new_st}`; use advance_stage"
                )
        violations = []
        seraph_check.check_raw_secrets_text(rel_norm, content, violations)
        if rel_norm.startswith("commons/"):
            patterns = seraph_check.load_keep_out(self.code_root, self.data_root)
            if any(p.search(content) for p in patterns):
                violations.append(("R-PRIV-02", rel_norm, "contains a phrase from keep-out.txt"))
        if violations:
            raise SeraphSecurityError("; ".join(f"[{r}] {m}" for r, _, m in violations))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        post_viols, _ = seraph_check.run_file_mode(self.code_root, str(target), data_root=self.data_root)
        return {
            "written": rel_norm,
            "ok": not post_viols,
            "warnings": [{"rule": r, "path": p, "message": m} for r, p, m in post_viols],
        }

    def search_commons(self, query, country=""):
        q = query.strip().lower()
        cc = country.strip().lower()
        if cc and not re.fullmatch(r"[a-z]{2}", cc):
            raise SeraphSecurityError(f"invalid country code `{country}` (expected 2-letter ISO code like `de` or `ie`)")
        hits = []
        for kind in ("playbooks", "claims"):
            base = self.code_root / "commons" / kind
            if not base.is_dir():
                continue
            base_real = Path(os.path.realpath(base))
            dirs = [base / cc] if cc else sorted(d for d in base.iterdir() if d.is_dir())
            for d in dirs:
                if not d.is_dir():
                    continue
                for md in sorted(d.glob("*.md")):
                    if md.name == "_index.md":
                        continue
                    try:
                        Path(os.path.realpath(md)).relative_to(base_real)
                    except ValueError:
                        continue
                    text = md.read_text(encoding="utf-8-sig", errors="replace")
                    if not q or q in text.lower() or q in md.stem.lower():
                        front, _ = seraph_check.parse_front(text)
                        front = front or {}
                        hits.append({
                            "kind": kind[:-1],
                            "path": md.relative_to(self.code_root).as_posix(),
                            "description": str(front.get("description") or md.stem),
                            "status": str(front.get("status") or ""),
                            "expires": str(front.get("expires") or ""),
                        })
        return hits

    def advance_stage(self, plan_slug, new_status):
        if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", plan_slug):
            raise SeraphSecurityError(f"invalid plan slug: {plan_slug}")
        st = new_status.strip().lower()
        if st not in VALID_PLAN_STATUSES:
            raise SeraphSecurityError(f"invalid status `{st}`; allowed: {', '.join(VALID_PLAN_STATUSES)}")
        ctx, _ = self._safe_resolve(f"plans/{plan_slug}/CONTEXT.md", write=True)
        if not ctx.is_file():
            raise FileNotFoundError(f"plan not found: plans/{plan_slug}/CONTEXT.md")
        plan_dir = ctx.parent
        text = ctx.read_text(encoding="utf-8-sig")
        front, _ = seraph_check.parse_front(text)
        front = front or {}
        cur_st = str(front.get("status") or "").strip().lower()
        size = str(front.get("size") or "").strip().lower()

        if st in ("verifying", "planning", "active", "done"):
            if not seraph_check.check_first_line_pass(plan_dir / "02_research" / "output" / "check.md"):
                raise SeraphSecurityError(f"cannot advance to `{st}`: 02_research/output/check.md is missing or not `pass`")
        if st in ("planning", "active", "done"):
            if not seraph_check.check_first_line_pass(plan_dir / "03_verify" / "output" / "check.md"):
                raise SeraphSecurityError(f"cannot advance to `{st}`: 03_verify/output/check.md is missing or not `pass`")
        if st in ("active", "done") and size == "full":
            if not seraph_check.check_first_line_pass(plan_dir / "04_plan" / "output" / "check.md"):
                raise SeraphSecurityError(f"cannot advance full plan to `{st}`: 04_plan/output/check.md is missing or not `pass`")
        if st == "done":
            if cur_st != "active":
                raise SeraphSecurityError(f"cannot mark plan `done` from `{cur_st}` (must reach `active` first)")
            steps_dir = plan_dir / "05_guide" / "output" / "steps"
            open_steps = []
            if steps_dir.is_dir():
                for sf in sorted(steps_dir.glob("*.md")):
                    sf_front, _ = seraph_check.parse_front(sf.read_text(encoding="utf-8-sig", errors="replace"))
                    if str((sf_front or {}).get("status", "")).strip().lower() == "todo":
                        open_steps.append(sf.name)
            if open_steps:
                raise SeraphSecurityError(f"cannot mark plan `done`: open step(s) remain ({', '.join(open_steps)})")

        updated, count = re.subn(r"^(status:\s*).*$", rf"\g<1>{st}", text, count=1, flags=re.M)
        if count == 0:
            raise SeraphSecurityError("plan CONTEXT.md is missing a `status:` line")
        ctx.write_text(updated, encoding="utf-8")
        return {"plan": plan_slug, "status": st}

    def fetch_source(self, url, key, publisher="", main_only=False):
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", str(key or "")):
            raise SeraphSecurityError(f"source key must be kebab-case: {key}")
        if not str(url or "").startswith(("http://", "https://")):
            raise SeraphSecurityError("URL must start with http:// or https://")
        cmd = [
            sys.executable, "-I", str(self.code_root / "_tools" / "fetch.py"),
            str(url), str(key), str(publisher or ""), "--root", str(self.code_root),
        ]
        if main_only:
            cmd.append("--main")
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            return {"ok": False, "error": res.stderr.strip() or res.stdout.strip() or "fetch failed"}
        raw_rel = f"commons/sources/raw/{key}.md"
        return {"ok": True, "path": raw_rel, "summary": res.stdout.strip()}

    def verify_quotes(self):
        cmd = [
            sys.executable, "-I", str(self.code_root / "_tools" / "quotes.py"),
            str(self.code_root / "commons"),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        output = (res.stdout + ("\n" + res.stderr if res.stderr else "")).strip()
        return {"ok": res.returncode == 0, "output": output}

    def check(self, mode="turn"):
        if mode == "all":
            violations, checked = seraph_check.run_all_mode(self.code_root, release=False, data_root=self.data_root)
        else:
            violations, checked = seraph_check.run_turn_mode(self.code_root, message="", data_root=self.data_root)
        violations = seraph_check.dedupe(violations)
        return {
            "ok": not violations,
            "checked": checked,
            "violations": [{"rule": r, "path": p, "message": m} for r, p, m in violations],
        }


def run_mcp_stdio(engine):
    try:
        from mcp.server.mcpserver import MCPServer
    except ImportError:
        try:
            from mcp.server.fastmcp import FastMCP as MCPServer  # fallback for SDK 1.x
        except ImportError:
            sys.exit("MCP Python SDK not installed. Run: pip install -e './doors[mcp]'")

    mcp = MCPServer("seraph")

    @mcp.tool()
    def seraph_now(days: int = 30, today: str = "") -> str:
        """Rebuild now.md and return what is overdue, due soon, at intake, money ahead, or stale."""
        return engine.now(days=days, today=today)

    @mcp.tool()
    def seraph_list_plans() -> str:
        """List all plans in the user's private data folder with title, status, and countries."""
        return json.dumps(engine.list_plans(), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_read_card(rel_path: str) -> str:
        """Read a Seraph card by workspace-relative path (USER.md, life/, docs/, plans/, commons/)."""
        return engine.read_card(rel_path)

    @mcp.tool()
    def seraph_write_card(rel_path: str, content: str) -> str:
        """Write a Seraph card after server-side R-PRIV-03 secret and R-GEN-01 checks."""
        return json.dumps(engine.write_card(rel_path, content), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_search_commons(query: str = "", country: str = "") -> str:
        """Search public verified playbooks and claims in commons/ by keyword and optional ISO country."""
        return json.dumps(engine.search_commons(query=query, country=country), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_advance_stage(plan_slug: str, new_status: str) -> str:
        """Advance a plan's status only after verifying the previous stage's check.md passed."""
        return json.dumps(engine.advance_stage(plan_slug=plan_slug, new_status=new_status), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_fetch_source(url: str, key: str, publisher: str = "", main_only: bool = False) -> str:
        """Fetch an official web page or born-digital PDF into commons/sources/raw/<key>.md (respects robots.txt)."""
        return json.dumps(engine.fetch_source(url=url, key=key, publisher=publisher, main_only=main_only), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_verify_quotes() -> str:
        """Run _tools/quotes.py commons to prove every quoted sentence matches its saved raw source verbatim."""
        return json.dumps(engine.verify_quotes(), indent=2, ensure_ascii=False)

    @mcp.tool()
    def seraph_check(mode: str = "turn") -> str:
        """Run Seraph deterministic rule checks ('turn' or 'all') and return JSON results."""
        return json.dumps(engine.check(mode=mode), indent=2, ensure_ascii=False)

    @mcp.prompt()
    def seraph_companion() -> str:
        """Calm-companion system instructions for Seraph MCP clients."""
        parts = []
        for rel in ("AGENTS.md", "_shared/voice.md", "_shared/privacy.md"):
            p = engine.code_root / rel
            if p.is_file():
                parts.append(p.read_text(encoding="utf-8-sig"))
        return "\n\n---\n\n".join(parts)

    mcp.run(transport="stdio")


def main():
    ap = argparse.ArgumentParser(description="Seraph stdio MCP server (Door 2 & Door 3 tool layer).")
    ap.add_argument("--root", help="Seraph code root (defaults to repo root)")
    ap.add_argument("--data-dir", help="Private data folder (overrides SERAPH_DATA_DIR / .seraph-data)")
    args = ap.parse_args()
    engine = SeraphEngine(code_root=args.root, data_root=args.data_dir)
    run_mcp_stdio(engine)


if __name__ == "__main__":
    main()
