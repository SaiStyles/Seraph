# Seraph

**A language model without a harness forgets your life by tomorrow and guesses the rules today.**

With Seraph, your own plain files and a library of verified official rules become the harness. Every claim is proved word for word against a fetched source, and every bureaucratic wall you clear leaves verified rules and playbooks behind in `commons/` so you never start from zero twice.

Named after the seraph of Isaiah 6, who touches a person's lips with a live coal to burn away falsehood before a word is spoken and then steps back so the human answers freely. Capable people do not need an AI to run their lives or hoard their secrets. They need the paperwork fog cleared, the exact law proved, colliding dates and money put in one place, and the decision left in their hands.

## How it works in practice: relocating for a new job

Say you accept a job in another city or country. You have a lease to exit, an employer notice period, a security deposit to recover, a move-in date that might trigger double rent, and family passports to check before booking travel.

1. Seraph loads the matching playbook from `commons/playbooks/` and asks the questions that change your options first: your true tenancy start date, whether the new employer offers relocation support or a flexible start date, whether the landlord may agree to shorter notice, and whether any family documents expire soon.
2. It reuses verified claims already in `commons/claims/` (and fetches any missing official statute or agency guidance with `_tools/fetch.py`), proving every quote word for word with `_tools/quotes.py` and checking all seven constraint rows (`subject`, `conditions`, `numbers`, `modality`, `exceptions`, `scope`, `quote-subject`). Anything still unverified is grouped at the bottom under one `Not checked yet:` line.
3. If you accidentally paste a raw IBAN, SSN, passport number, or card number for a deposit refund or form, `R-PRIV-03` blocks the write before it touches disk. Seraph stores only a pointer (`vault-ref: Bitwarden > Main Bank`) and drafts your termination notice and emails with `[FILL: IBAN (from your password manager)]` placeholders.
4. `_tools/now.py` lines up your statutory tenancy notice, employer notice, deposit return date, and document expiry dates in `now.md`, summing rent and deposit cash flows per currency in `Money ahead` so overlaps show up immediately.

The folders, templates, and verification gates stay behind the scenes. In chat, you get verified rules with checked dates, clear trade-offs, copy-ready letters, and one live schedule.

## Architecture

Seraph keeps the entire core in pure Python stdlib (`_tools/`), built on [ICM, the Interpretable Context Methodology](https://github.com/RinDig/icm-architect). Each stage loads only the files it needs, and deterministic hooks enforce behavior across agents.

| Component | Role |
|---|---|
| `AGENTS.md`, `CONTEXT.md`, `_shared/`, `_templates/` | File-based workflow (`intake`, `research`, `verify`, `plan`, `guide`) with strict stage checks and minimal context loading. |
| `commons/claims/` and `commons/playbooks/` | Public library of verified rules (50+ claims, 102 verbatim quotes across DE, IE, PL, ID, and EU) plus life-moment playbooks for common traps and knock-ons. |
| `_tools/check.py` + cross-agent hooks | Deterministic rule engine (`R-GEN-01` through `R-VOICE-01`) wired into `PreToolUse`, `PostToolUse`, and `Stop` hooks for Antigravity, Claude Code, Codex CLI, and Gemini CLI. |
| `_tools/quotes.py` and `_tools/fetch.py` | Unicode-aware verbatim quote checker (flags cuts that drop negations). `fetch.py` respects `robots.txt`, detects HTTP 200 bot challenges, and extracts born-digital PDFs with `Page N` markers via optional `pypdf`. |
| `_tools/now.py` and `_tools/schedule_install.py` | Zero-token aggregator for overdue items, 30-day deadlines, stalled intake plans, per-currency `Decimal` money ahead, RFC 5545 `.ics` export, and privacy-safe `ntfy` reminders via OS timers (`systemd`, `cron`, `launchd`). |
| `doors/mcp_server.py` | Optional local stdio MCP server (official MCP Python SDK v2) with realpath symlink containment, server-side `R-PRIV-03` secret blocking, and server-side stage-gate enforcement. |
| `tests/evals/` and `_tools/passk.py` | Harbor-compatible evaluation tasks and a tau-bench `pass^k` reliability scorer reporting failure rates per rule ID. |

## Privacy without custom crypto

Seraph avoids two common traps: rolling custom encryption that locks users out of their own data, and unlocking password-manager CLIs inside an agent shell where prompt injection can read secrets.

1. Set `SERAPH_DATA_DIR` (or `.seraph-data`) to keep your private life folder (`USER.md`, `life/`, `docs/`, `plans/`, `now.md`) physically outside this public repository, protected by OS full-disk encryption (FileVault, BitLocker, LUKS2) or Cryptomator for cloud sync.
2. Keep raw passport numbers, SSNs, IBANs, Aadhaar, payment cards, German Steuer-IDs, Indian PANs, private keys, and PDF scans in your own password manager (Bitwarden, KeePassXC, 1Password) or cold vault. Seraph cards hold only dates and pointers (`vault-ref:`, `file-ref:`), and `R-PRIV-03` checksummed detectors block raw IDs before write.
3. Print `_templates/emergency-sheet.md` to record recovery keys offline by hand, and back up your private folder as a filename-hiding tarball encrypted to two independent `age` recipients (daily key plus offline recovery key):

```bash
python3 -I _tools/backup.py --out ~/Backups/seraph.tar.age -r <primary-key> -r <recovery-key>
python3 -I _tools/backup.py --verify ~/Backups/seraph.tar.age -i ~/.config/age/key.txt
```

## Quickstart

### Coding agents (Antigravity, Claude Code, Codex CLI, OpenCode)

```bash
git clone https://github.com/SaiStyles/Seraph.git
cd Seraph
export SERAPH_DATA_DIR=~/SeraphLife
```

Open the folder in your coding agent and say hello. It reads `AGENTS.md`, sets up your private cards in `SERAPH_DATA_DIR`, and activates project hooks (`.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, `.gemini/settings.json`).

Run zero-token updates and reminders anytime:

```bash
python3 -I _tools/now.py --ics ~/seraph.ics
python3 -I _tools/now.py --notify https://ntfy.sh/your-private-topic
python3 -I _tools/schedule_install.py --notify https://ntfy.sh/your-private-topic --apply
```

### Portable skill, plugin, and local stdio MCP

- Skill: `.agents/skills/seraph/SKILL.md`
- Plugin manifest: `.claude-plugin/plugin.json` (importable in Antigravity CLI via `agy plugin import`)
- Local stdio MCP server (optional extras; `_tools/` stays pure stdlib):

```bash
pip install -e "./doors[mcp,pdf]"
python3 doors/mcp_server.py
```

## Contributing to `commons/`

Add verified rules (`commons/claims/<cc>/`) or life-moment playbooks (`commons/playbooks/<cc>/`), then run the release checks before opening a pull request:

```bash
python3 -I _tools/quotes.py commons
python3 -I _tools/check.py --all --release
```

MIT License. Built on [ICM, the Interpretable Context Methodology](https://github.com/RinDig/icm-architect).
