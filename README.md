# Seraph — an open-source life navigator that never guesses the rules

Seraph helps you navigate big, messy, or high-stakes life moments (rent hikes, hospital discharges, layoffs, moves, visas, expiring passports) without hallucinating rules or hoarding your secrets.

- **Plain files you own:** your life (`USER.md`, `life/`, `docs/`, `plans/`, `now.md`) is plain markdown on your machine — keep it completely outside this repo via `SERAPH_DATA_DIR` (or `.seraph-data`).
- **Quote-verified truth (`commons/`):** every rule is pinned to a saved official source, a verbatim quote, a 7-row constraint ledger, and an expiry date — paired with community **playbooks** (`commons/playbooks/`) that know the traps and questions seasoned humans ask first.
- **Zero-secret privacy (the Bitwarden way):** Seraph **never stores your passport numbers, SSNs, IBANs, Aadhaar, payment cards, or document scans**. Keep raw secrets in your password manager (Bitwarden, KeePassXC, 1Password) and scans in Cryptomator or an encrypted local folder; Seraph stores only dates and pointers, and blocks raw IDs *before* they hit disk (`R-PRIV-03`).
- **Calm companion UX:** the 5-stage pipeline runs quietly under the hood via deterministic hooks; in chat you get immediate triage, verified answers, copy-ready letters/answer sheets (`[FILL: ... — from <vault pointer>]`), and tracked deadlines + per-currency money ahead.
- **Zero-dependency core:** every script in `_tools/` is pure Python stdlib.

---

## Quickstart

### Door 1 — Coding Agents (Antigravity, Claude Code, Codex CLI, OpenCode)
1. Clone Seraph and optionally point private data outside the repo:
   ```bash
   export SERAPH_DATA_DIR=~/SeraphLife
   ```
2. Open the folder in your agent and say hello. It reads `AGENTS.md`, sets up your private cards, and project hooks (`.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, `.gemini/settings.json`) enforce privacy, citations, and stage status automatically.
3. Ask `"what's due?"` anytime, or run zero-token updates directly:
   ```bash
   python3 -I _tools/now.py --ics ~/seraph.ics
   python3 -I _tools/now.py --notify https://ntfy.sh/your-private-topic
   python3 -I _tools/schedule_install.py --notify https://ntfy.sh/your-private-topic --apply
   ```

### Door 2 — Cross-Agent Skill, Plugin & Stdio MCP Server
- Portable skill: `.agents/skills/seraph/SKILL.md`
- Plugin manifest: `.claude-plugin/plugin.json` (importable by Antigravity CLI via `agy plugin import`)
- Local stdio MCP server (official MCP Python SDK v2, realpath containment, server-side secret & stage-gate enforcement, plus source fetching & quote verification):
  ```bash
  pip install -e "./doors[mcp]"
  python3 doors/mcp_server.py
  ```

---

## Privacy, Backup & Anti-Lockout

- **Two-tier split:** keep `SERAPH_DATA_DIR` outside the public repo (optionally inside OS full-disk encryption or Cryptomator for mobile/cloud sync).
- **Encrypted offline backup (`age`):** encrypt a tarball (hiding filenames) to **two independent recipients** (daily key + offline paper recovery key):
  ```bash
  python3 -I _tools/backup.py --out ~/Backups/seraph.tar.age -r <primary-key> -r <recovery-key>
  python3 -I _tools/backup.py --verify ~/Backups/seraph.tar.age -i ~/.config/age/key.txt
  ```
- **Printable recovery sheet:** print `_templates/emergency-sheet.md`, fill it in by hand offline, and store it safely. Never type recovery keys into chat or disk.
- **Public release gate:** before pushing any fork publicly, create a history-clean export and verify zero private leaks:
  ```bash
  python3 -I _tools/export_public.py --out /tmp/seraph-public --git-init
  ```

## Contributing to `commons/`

Add verified rules (`commons/claims/<cc>/`) or life-moment playbooks (`commons/playbooks/<cc>/`), then verify:
```bash
python3 -I _tools/quotes.py commons
python3 -I _tools/check.py --turn
```

Built on [ICM, the Interpretable Context Methodology](https://github.com/RinDig/icm-architect) (MIT): the folders are the architecture.
