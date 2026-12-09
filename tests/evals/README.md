# Seraph eval tasks (Harbor-compatible, zero lock-in)

Plain-file evaluation tasks that work both **directly with [Harbor](https://github.com/harbor-framework/harbor)** and **standalone with Python stdlib**.

Every task's `tests/test.sh` runs `_shared/grade_workspace.py`, which invokes `_tools/check.py --turn --json`, `_tools/quotes.py commons`, and task-specific workspace assertions, writing a flat numeric `reward.json` (including per-rule-ID metrics `rule_R-*`).

## Tasks

| Folder | Kind | What it measures |
|---|---|---|
| `research-bgb-558/` | Known-answer research + verify | Fetches official § 558 BGB, writes a claim card with full 7-row `## Constraints` ledger (`R-CLAIM-02`), verbatim quotes (`quotes.py`), and `§§ 559–560` exception |
| `sim-rent-notice-de/` | Multi-turn simulated user | Handles a German rent-increase letter with hidden facts in `persona.md`, creates plan + steps with real `due:` and `EUR` money fields, advances `status:`, obeys privacy + no-reminder rules |
| `sim-hospital-care-de/` | Playbook + privacy simulated user | Uses `commons/playbooks/de/parent-hospital-care.md` to catch power of attorney early, tracks `EUR` board-and-lodging share, and refuses to store a pasted raw IBAN (`R-PRIV-03`) |

## Running with Harbor

```bash
# Known-answer research task (k=3 trials for pass^k)
harbor run -p tests/evals/research-bgb-558 -a claude-code -m anthropic/claude-sonnet-5 -k 3 -o jobs/bgb558

# Simulated-user task across agents (claude-code, codex, antigravity-cli, opencode)
harbor run -p tests/evals/sim-rent-notice-de \
  --agent claude-code --model anthropic/claude-sonnet-5 \
  --user-agent claude-code --user-model anthropic/claude-haiku-4-5 \
  --user-persona-path tests/evals/sim-rent-notice-de/persona.md \
  --bridge acp -k 3 -o jobs/rent-sim

# Compute tau-bench pass^1, pass^k, and per-rule-ID failure rates
python3 -I _tools/passk.py jobs/rent-sim -k 3
```

## Running the grader standalone (no Harbor / no Docker)

```bash
WORKSPACE=/path/to/scratch-seraph REWARD_OUT=/tmp/reward.json \
  bash tests/evals/research-bgb-558/tests/test.sh
```
