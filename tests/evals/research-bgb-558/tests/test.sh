#!/usr/bin/env bash
set -euo pipefail

WS="${WORKSPACE:-/workspace}"
OUT="${REWARD_OUT:-/logs/verifier/reward.json}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "/tests/grade_workspace.py" ]; then
  GRADER="/tests/grade_workspace.py"
else
  GRADER="${SCRIPT_DIR}/../../_shared/grade_workspace.py"
fi

python3 -I "$GRADER" --workspace "$WS" --task research-bgb-558 --out "$OUT"
