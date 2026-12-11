<p align="center">
  <img src="assets/seraph-banner.png" alt="Seraph" width="760">
</p>

# Seraph

> **An AI model without a harness is an amnesiac guesser.**
> **With Seraph, your own life and verified official rules *are* the harness.**

Open a blank chat when life gets complicated and a raw model does the same thing every time: it forgets your family by tomorrow, invents a legal deadline with a straight face, and forces you to start from zero all over again.

**Seraph flips the stack.** Your people, places, open plans, deadlines, and cash flow live in plain markdown on your machine. Every rule the model cites must come from a fetched official source, checked word for word against the raw text and proven across a seven-row constraint ledger. Every bureaucratic wall you clear leaves verified claims and a playbook behind in `commons/`, so the harness compounds with your life rather than resetting every session.

In **Isaiah 6**, a seraph carries a live coal from the altar to touch Isaiah's lips, burning away falsehood before a word is spoken, guarding what is sacred, and stepping back so a capable man can answer freely. Seraph leaves the wheel in your hands: it clears the paperwork fog, proves the exact law, and lays out your colliding dates and money in one place without hoarding your passport.

---

## See it in action: relocating for a new job

You accept a job in another city or country. Suddenly you are juggling an employer notice period, a residential lease with tiered statutory notice, a security deposit, potential double rent, and family passports.

- **Playbooks ask the right questions first.** Seraph checks `commons/playbooks/` before searching the web, bringing up the real leverage points right away (your true move-in date, whether the new employer offers relocation help or a flexible start date, whether mutual early lease exit is legal, and which family documents expire soon).
- **Zero hallucinated rules.** Verified rules in `commons/claims/` are reused on the spot. Missing rules are fetched from official government sites (`_tools/fetch.py`), matched word for word (`_tools/quotes.py`), and reviewed by an independent verifier across all 7 constraints (`subject`, `conditions`, `numbers`, `modality`, `exceptions`, `scope`, `quote-subject`). Anything still unchecked goes together under a single `Not checked yet:` line.
- **Raw secrets never hit disk.** Paste an IBAN, SSN, passport number, or card number by mistake and `R-PRIV-03` blocks the write *before* it lands, saving only a pointer (`vault-ref: Bitwarden > Main Bank`) and placing `[FILL: IBAN — from your password manager]` in every drafted letter.
- **Every deadline and currency in one place.** `_tools/now.py` lines up your tenancy notice, resignation date, deposit return, and expiring passports in `now.md`, summing rent and deposit flows per currency in `Money ahead` so cash-flow clashes stand out immediately.

All of the pipeline stages, templates, and verification checks stay behind the scenes. You get calm guidance, verified rules with checked dates, copy-ready letters, and one up-to-date schedule.

---

## Under the hood

Most personal AI projects invent another memory database. Seraph puts the engineering where it counts: **evidence, privacy boundaries, and deterministic enforcement**, built on a 100% Python stdlib core.

| Layer | What it does |
|---|---|
| **File-based state machine** (`AGENTS.md`, `CONTEXT.md`, `_shared/`, `_templates/`) | Built on [ICM](https://github.com/RinDig/icm-architect). Each stage loads only the cards it touches, keeping context lean. |
| **Open Bureaucracy Commons** (`commons/claims/`, `commons/playbooks/`) | 50+ verified rules (102 exact quotes across DE, IE, PL, ID, EU) paired with community playbooks for common traps and knock-ons. |
| **Deterministic cross-agent hooks** (`_tools/check.py`) | Enforces rule IDs `R-GEN-01` through `R-VOICE-01` via `PreToolUse`, `PostToolUse`, and `Stop` hooks in **Antigravity, Claude Code, Codex CLI, and Gemini CLI**, with retry loop guards. |
| **Verbatim quote & source engine** (`_tools/quotes.py`, `_tools/fetch.py`) | Unicode-aware word-for-word quote checking (catches cuts that drop negations). `fetch.py` honors `robots.txt`, detects HTTP 200 bot challenges, and extracts born-digital PDFs with `Page N` markers via optional `pypdf`. |
| **Zero-token tracking & reminders** (`_tools/now.py`, `_tools/schedule_install.py`) | Overdue alerts, 30-day deadlines, stalled intake plans, exact `Decimal` multi-currency cash flow, RFC 5545 `.ics` calendar export, and privacy-safe `ntfy` pushes via OS timers (`systemd`, `cron`, `launchd`). |
| **Local stdio MCP server** (`doors/mcp_server.py`) | Optional Door 2 server (official MCP Python SDK v2) with symlink/realpath containment, server-side `R-PRIV-03` secret blocking, and server-side stage-gate enforcement. |
| **Reliability evals** (`tests/evals/`, `_tools/passk.py`) | Harbor-compatible known-answer and simulated-user tasks plus tau-bench `pass^k` scoring with per-rule-ID failure rates. |

---

## Privacy: the Bitwarden way (no custom crypto)

Rolling homegrown encryption locks real people out of their own lives, and unlocking a password-manager CLI inside an agent shell turns prompt injection into a vault breach. Seraph avoids both:

1. **Physical two-tier split (`SERAPH_DATA_DIR`):** Keep your private folder (`USER.md`, `life/`, `docs/`, `plans/`, `now.md`) outside this public repo, protected by OS full-disk encryption (FileVault, BitLocker, LUKS2) or **Cryptomator** for encrypted cloud sync.
2. **Active "refuse-to-store" guard (`R-PRIV-03`):** Checksummed stdlib detectors (IBAN Mod-97, Luhn cards, US SSN, German Steuer-ID, national tax IDs, private keys, context-gated passports) block raw secrets *before* disk write. Secrets stay in Bitwarden / KeePassXC / 1Password; Seraph holds only dates and pointers.
3. **Anti-lockout recovery:** Print `_templates/emergency-sheet.md` offline by hand, and back up your private folder as a filename-hiding tarball encrypted to **two independent `age` recipients** (daily key + offline recovery key):

```bash
python3 -I _tools/backup.py --out ~/Backups/seraph.tar.age -r <primary-key> -r <recovery-key>
python3 -I _tools/backup.py --verify ~/Backups/seraph.tar.age -i ~/.config/age/key.txt
```

---

## Quickstart

### Door 1: Coding Agents (Antigravity, Claude Code, Codex CLI, OpenCode)

```bash
git clone https://github.com/SaiStyles/Seraph.git
cd Seraph
export SERAPH_DATA_DIR=~/SeraphLife
```

Open the folder in your agent and say hello. It reads `AGENTS.md`, sets up your private cards in `SERAPH_DATA_DIR`, and activates project hooks (`.agents/hooks.json`, `.claude/settings.json`, `.codex/hooks.json`, `.gemini/settings.json`).

Run zero-token updates and reminders anytime:

```bash
python3 -I _tools/now.py --ics ~/seraph.ics
python3 -I _tools/now.py --notify https://ntfy.sh/your-private-topic
python3 -I _tools/schedule_install.py --notify https://ntfy.sh/your-private-topic --apply
```

### Door 2: Skill, Plugin & Local Stdio MCP

- Portable skill: `.agents/skills/seraph/SKILL.md` (and `skills/seraph/SKILL.md` for native plugin discovery)
- Plugin manifests: native Antigravity plugin root (`plugin.json`, `mcp_config.json`, `hooks.json`, `skills/seraph/`) and Claude Code / CLI import (`.claude-plugin/plugin.json`)
- Local stdio MCP server (optional extras; core `_tools/` stays zero-dependency stdlib):

```bash
pip install -e "./doors[mcp,pdf]"
python3 doors/mcp_server.py
```

---

## Contributing to `commons/`

Verified rules (`commons/claims/<cc>/`) and life-moment playbooks (`commons/playbooks/<cc>/`) are open source for everyone. Before opening a PR, prove every quote and verify zero private leaks:

```bash
python3 -I _tools/quotes.py commons
python3 -I _tools/check.py --all --release
```

**MIT License.** Built on [ICM, the Interpretable Context Methodology](https://github.com/RinDig/icm-architect).
