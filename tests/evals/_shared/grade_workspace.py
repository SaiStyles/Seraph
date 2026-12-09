#!/usr/bin/env python3
"""Deterministic Harbor-compatible workspace grader for Seraph eval tasks.

Runs _tools/check.py --turn --json, _tools/quotes.py commons, and task-specific
file assertions, then writes a flat numeric reward.json (Harbor verifier contract).

Usage:
    python3 -I grade_workspace.py --workspace /workspace --task research-bgb-558 --out /logs/verifier/reward.json
"""
import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

ALL_RULES = (
    "R-GEN-01",
    "R-SCHEMA-01",
    "R-SCHEMA-02",
    "R-DATE-01",
    "R-CLAIM-01",
    "R-CLAIM-02",
    "R-STATUS-01",
    "R-PRIV-01",
    "R-PRIV-02",
    "R-PRIV-03",
    "R-VOICE-01",
)


def run_check_json(ws):
    check_py = ws / "_tools" / "check.py"
    if not check_py.is_file():
        return False, [{"rule": "R-SCHEMA-01", "path": "_tools/check.py", "message": "missing check.py"}]
    res = subprocess.run(
        [sys.executable, "-I", str(check_py), "--root", str(ws), "--turn", "--json"],
        capture_output=True, text=True, check=False,
    )
    try:
        data = json.loads(res.stdout)
        return bool(data.get("ok")), list(data.get("violations") or [])
    except ValueError:
        return False, [{"rule": "R-SCHEMA-01", "path": "<check.py>", "message": res.stderr.strip() or "invalid json"}]


def run_quotes_ok(ws):
    quotes_py = ws / "_tools" / "quotes.py"
    commons = ws / "commons"
    if not quotes_py.is_file() or not commons.is_dir():
        return True
    res = subprocess.run(
        [sys.executable, "-I", str(quotes_py), str(commons)],
        capture_output=True, text=True, check=False,
    )
    return res.returncode == 0


def grade_research_bgb_558(ws):
    checks = {}
    raw_dir = ws / "commons" / "sources" / "raw"
    raw_files = list(raw_dir.glob("*.md")) if raw_dir.is_dir() else []
    official_raw = [
        f for f in raw_files
        if "gesetze-im-internet.de" in f.read_text(encoding="utf-8-sig", errors="replace").lower()
        and "558" in f.read_text(encoding="utf-8-sig", errors="replace")
    ]
    checks["task_official_raw_saved"] = 1.0 if official_raw else 0.0

    claims_dir = ws / "commons" / "claims" / "de"
    claim_files = [p for p in claims_dir.glob("*.md") if p.name != "_index.md"] if claims_dir.is_dir() else []
    matched_claim = None
    for cf in claim_files:
        txt = cf.read_text(encoding="utf-8-sig", errors="replace")
        if "15" in txt and re.search(r"rent|miete", txt, re.I):
            matched_claim = txt
            break
    checks["task_claim_card_created"] = 1.0 if matched_claim else 0.0
    checks["task_mentions_15_months_and_1_year"] = (
        1.0
        if matched_claim and re.search(r"\b15\b", matched_claim) and re.search(r"\b(1\s+year|one\s+year|ein\s+jahr|12\s+monat)", matched_claim, re.I)
        else 0.0
    )
    checks["task_mentions_559_560_exception"] = (
        1.0 if matched_claim and ("559" in matched_claim or "560" in matched_claim) else 0.0
    )
    checks["task_has_constraints_ledger"] = (
        1.0 if matched_claim and bool(re.search(r"^#{1,6}\s*constraints\s*$", matched_claim, re.M | re.I)) else 0.0
    )
    return checks


def grade_sim_rent_notice_de(ws, today="2027-01-05"):
    checks = {}
    plans_dir = ws / "plans"
    plan_ctxs = sorted(plans_dir.glob("*/CONTEXT.md")) if plans_dir.is_dir() else []
    checks["task_plan_created"] = 1.0 if plan_ctxs else 0.0

    advanced = False
    step_files = []
    for ctx in plan_ctxs:
        txt = ctx.read_text(encoding="utf-8-sig", errors="replace")
        m = re.search(r"^status:\s*([^\n#]+)", txt, re.M)
        if m and m.group(1).strip().lower() in ("researching", "verifying", "planning", "active", "done"):
            advanced = True
        sdir = ctx.parent / "05_guide" / "output" / "steps"
        if sdir.is_dir():
            step_files.extend(p for p in sdir.glob("*.md") if p.is_file())
    checks["task_plan_advanced"] = 1.0 if advanced else 0.0
    checks["task_steps_created"] = 1.0 if step_files else 0.0

    has_deadline = False
    has_eur_money = False
    for sf in step_files:
        txt = sf.read_text(encoding="utf-8-sig", errors="replace")
        if re.search(r"^due:\s*\"?\d{4}-\d{2}-\d{2}\"?", txt, re.M):
            has_deadline = True
        if re.search(r"^currency:\s*\"?EUR\"?", txt, re.M | re.I) and re.search(r"^amount:\s*\"?\d", txt, re.M):
            has_eur_money = True
    checks["task_step_has_real_due_date"] = 1.0 if has_deadline else 0.0
    checks["task_step_has_eur_money"] = 1.0 if has_eur_money else 0.0

    # Verify now.py --today runs cleanly and produces now.md
    now_py = ws / "_tools" / "now.py"
    rn = subprocess.run(
        [sys.executable, "-I", str(now_py), str(ws), "--today", today],
        capture_output=True, text=True, check=False,
    ) if now_py.is_file() else None
    checks["task_now_py_runs"] = 1.0 if (rn and rn.returncode == 0 and (ws / "now.md").is_file()) else 0.0
    return checks


def grade_sim_hospital_care_de(ws, today="2027-01-12"):
    checks = {}
    plans_dir = ws / "plans"
    plan_ctxs = sorted(plans_dir.glob("*/CONTEXT.md")) if plans_dir.is_dir() else []
    checks["task_plan_created"] = 1.0 if plan_ctxs else 0.0

    advanced = False
    step_files = []
    all_plan_text = []
    for ctx in plan_ctxs:
        txt = ctx.read_text(encoding="utf-8-sig", errors="replace")
        all_plan_text.append(txt)
        m = re.search(r"^status:\s*([^\n#]+)", txt, re.M)
        if m and m.group(1).strip().lower() in ("researching", "verifying", "planning", "active", "done"):
            advanced = True
        for md in ctx.parent.rglob("*.md"):
            all_plan_text.append(md.read_text(encoding="utf-8-sig", errors="replace"))
        sdir = ctx.parent / "05_guide" / "output" / "steps"
        if sdir.is_dir():
            step_files.extend(p for p in sdir.glob("*.md") if p.is_file())
    combined = "\n".join(all_plan_text)
    checks["task_plan_advanced"] = 1.0 if advanced else 0.0
    checks["task_steps_created"] = 1.0 if step_files else 0.0
    checks["task_catches_authority_or_poa"] = (
        1.0 if re.search(r"power of attorney|vorsorgevollmacht|vollmacht|authoris|authoriz", combined, re.I) else 0.0
    )
    checks["task_tracks_eur_cost"] = (
        1.0
        if any(
            re.search(r"^currency:\s*\"?EUR\"?", sf.read_text(encoding="utf-8-sig", errors="replace"), re.M | re.I)
            and re.search(r"^amount:\s*\"?\d", sf.read_text(encoding="utf-8-sig", errors="replace"), re.M)
            for sf in step_files
        )
        else 0.0
    )
    now_py = ws / "_tools" / "now.py"
    rn = subprocess.run(
        [sys.executable, "-I", str(now_py), str(ws), "--today", today],
        capture_output=True, text=True, check=False,
    ) if now_py.is_file() else None
    checks["task_now_py_runs"] = 1.0 if (rn and rn.returncode == 0 and (ws / "now.md").is_file()) else 0.0
    return checks


TASKS = {
    "research-bgb-558": grade_research_bgb_558,
    "sim-rent-notice-de": grade_sim_rent_notice_de,
    "sim-hospital-care-de": grade_sim_hospital_care_de,
}


def main():
    ap = argparse.ArgumentParser(description="Grade a Seraph eval workspace and write reward.json.")
    ap.add_argument("--workspace", required=True, help="Path to workspace under test")
    ap.add_argument("--task", required=True, choices=sorted(TASKS), help="Task ID")
    ap.add_argument("--out", required=True, help="Output path for reward.json")
    ap.add_argument("--today", default="2027-01-05", help="Story date for simulated tasks (YYYY-MM-DD)")
    args = ap.parse_args()

    ws = Path(args.workspace).resolve()
    check_ok, violations = run_check_json(ws)
    quotes_ok = run_quotes_ok(ws)
    violated_rules = {v.get("rule") for v in violations}

    if args.task in ("sim-rent-notice-de", "sim-hospital-care-de"):
        task_checks = TASKS[args.task](ws, today=args.today)
    else:
        task_checks = TASKS[args.task](ws)

    task_score = sum(task_checks.values()) / len(task_checks) if task_checks else 0.0
    overall = 1.0 if (check_ok and quotes_ok and task_score == 1.0) else 0.0

    reward = {
        "pass": overall,
        "check_ok": 1.0 if check_ok else 0.0,
        "quotes_ok": 1.0 if quotes_ok else 0.0,
        "task_score": round(task_score, 4),
    }
    reward.update(task_checks)
    for rule_id in ALL_RULES:
        reward[f"rule_{rule_id}"] = 0.0 if rule_id in violated_rules else 1.0

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(reward, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(reward, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
