#!/usr/bin/env bash
set -euo pipefail

WS="${WORKSPACE:-/workspace}"
OUT="${REWARD_OUT:-/logs/verifier/reward.json}"
TODAY="${SERAPH_TODAY:-2027-01-05}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

if [ -f "/tests/grade_workspace.py" ]; then
  GRADER="/tests/grade_workspace.py"
else
  GRADER="${SCRIPT_DIR}/../../_shared/grade_workspace.py"
fi

python3 -I "$GRADER" --workspace "$WS" --task sim-rent-notice-de --today "$TODAY" --out "$OUT"
