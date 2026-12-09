#!/usr/bin/env python3
"""Compute tau-bench pass^k reliability and per-rule-ID failure rates over Harbor/local eval logs.

Usage:
    python3 -I _tools/passk.py <jobs-dir-or-reward-files...> [-k K] [--threshold 1.0] [--json]

Walks <jobs-dir> for verifier reward.json (and reward.txt) files, groups trials by task, and prints:
  - pass^1 and pass^k = C(c, k) / C(n, k) per task and macro-averaged across tasks
  - per-rule-ID compliance rates from `rule_R-*` keys written by grade_workspace.py

Standard library only.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

SKIP_PATH_PARTS = {"verifier", "logs", "outputs", "results", "artifacts"}
TRIAL_DIR_RE = re.compile(r"^(?:trial|attempt|run|rep)[-_]?\d+$", re.I)


def infer_task_name(reward_file, root):
    try:
        rel_parts = list(reward_file.resolve().relative_to(root.resolve()).parts[:-1])
    except ValueError:
        rel_parts = list(reward_file.parts[:-1])
    cleaned = [p for p in rel_parts if p.lower() not in SKIP_PATH_PARTS and not TRIAL_DIR_RE.match(p)]
    if not cleaned:
        return reward_file.parent.name or "default"
    candidate = cleaned[-1]
    # Harbor trial folders are typically "<task-name>__<random-or-trial-id>"
    if "__" in candidate:
        return candidate.split("__", 1)[0]
    return candidate


def load_reward(path):
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            return {"pass": 0.0}
        return data
    # Plain reward.txt
    raw = path.read_text(encoding="utf-8-sig").strip()
    try:
        val = float(raw.splitlines()[0].strip()) if raw else 0.0
    except ValueError:
        val = 0.0
    return {"pass": val}


def extract_pass_score(data):
    for key in ("pass", "reward", "score"):
        if key in data and isinstance(data[key], (int, float)):
            return float(data[key])
    return 0.0


def pass_pow_k(n, c, k):
    if n < k or k <= 0:
        return None
    if c < k:
        return 0.0
    return math.comb(c, k) / math.comb(n, k)


def collect_trials(inputs):
    trials = []
    for item in inputs:
        p = Path(item)
        if p.is_file():
            data = load_reward(p)
            task = str(data.get("task") or infer_task_name(p, p.parent.parent))
            trials.append((task, data))
        elif p.is_dir():
            found = sorted(p.rglob("reward.json"))
            seen_dirs = {f.parent for f in found}
            for txt in sorted(p.rglob("reward.txt")):
                if txt.parent not in seen_dirs:
                    found.append(txt)
            for rf in found:
                data = load_reward(rf)
                task = str(data.get("task") or infer_task_name(rf, p))
                trials.append((task, data))
    return trials


def main():
    ap = argparse.ArgumentParser(description="Compute tau-bench pass^k and per-rule-ID failure rates.")
    ap.add_argument("inputs", nargs="+", help="Harbor jobs directory or reward.json/reward.txt files")
    ap.add_argument("-k", type=int, default=0, help="k for pass^k (default: min trial count across tasks, or 1)")
    ap.add_argument("--threshold", type=float, default=1.0, help="Minimum pass score counted as success (default: 1.0)")
    ap.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON report")
    args = ap.parse_args()

    trials = collect_trials(args.inputs)
    if not trials:
        sys.exit("no reward.json or reward.txt files found")

    by_task = {}
    rule_stats = {}  # rule_id -> [passed, total]
    for task, data in trials:
        score = extract_pass_score(data)
        by_task.setdefault(task, []).append(score >= args.threshold)
        for key, val in data.items():
            if key.startswith("rule_") and isinstance(val, (int, float)):
                rule_id = key[len("rule_"):]
                passed, total = rule_stats.get(rule_id, (0, 0))
                rule_stats[rule_id] = (passed + (1 if val >= args.threshold else 0), total + 1)

    k = args.k if args.k > 0 else min(len(v) for v in by_task.values())

    task_rows = []
    pass1_vals, passk_vals = [], []
    for task in sorted(by_task):
        outcomes = by_task[task]
        n = len(outcomes)
        c = sum(1 for ok in outcomes if ok)
        p1 = c / n
        pk = pass_pow_k(n, c, k)
        pass1_vals.append(p1)
        if pk is not None:
            passk_vals.append(pk)
        task_rows.append({"task": task, "n": n, "passed": c, "pass_1": round(p1, 4), "pass_k": None if pk is None else round(pk, 4)})

    avg_p1 = sum(pass1_vals) / len(pass1_vals)
    avg_pk = (sum(passk_vals) / len(passk_vals)) if passk_vals else None

    rule_rows = []
    for rule_id, (passed, total) in sorted(rule_stats.items(), key=lambda kv: (kv[1][0] / kv[1][1], kv[0])):
        fails = total - passed
        rule_rows.append({
            "rule": rule_id,
            "passed": passed,
            "failed": fails,
            "total": total,
            "rate": round(passed / total, 4),
        })

    summary = {
        "k": k,
        "tasks": len(task_rows),
        "trials": len(trials),
        "pass_1": round(avg_p1, 4),
        "pass_k": None if avg_pk is None else round(avg_pk, 4),
        "by_task": task_rows,
        "by_rule": rule_rows,
    }

    if args.as_json:
        print(json.dumps(summary, indent=2))
        return

    pk_str = f"{avg_pk:.1%}" if avg_pk is not None else "n/a (need n >= k)"
    print(f"Seraph eval reliability ({len(task_rows)} task(s), {len(trials)} trial(s), k={k}):")
    print(f"  pass^1 = {avg_p1:.1%}   pass^{k} = {pk_str}")
    print("\nBy task:")
    for row in task_rows:
        rpk = f"{row['pass_k']:.1%}" if row["pass_k"] is not None else "n/a"
        print(f"  - {row['task']}: {row['passed']}/{row['n']} (pass^1={row['pass_1']:.1%}, pass^{k}={rpk})")
    if rule_rows:
        failing = [r for r in rule_rows if r["failed"] > 0]
        print("\nPer-rule compliance (failures first):")
        for r in (failing or rule_rows):
            print(f"  - {r['rule']}: {r['passed']}/{r['total']} passed ({r['failed']} fail, {r['rate']:.1%})")


if __name__ == "__main__":
    main()
