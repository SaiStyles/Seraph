<p align="center">
  <img src="assets/seraph-banner.png" alt="Seraph" width="760">
</p>

# Seraph

> **The verified-rules layer for personal AI agents.**
> **Every official rule carries an exact quote, a source link, and the date it was checked. All your deadlines and money sit on one page.**

Seraph plugs into the AI agent you already use for work (Claude Code, Antigravity, Codex CLI, OpenCode) for everything outside your code: rent increases, visas, leases, hospital stays, layoffs, and expiring documents. It is **not** a coding harness and stays silent in your software repos.

---

## Install in one line

**Claude Code (plugin marketplace):**

```text
/plugin install seraph --marketplace SaiStyles/Seraph
```

**Antigravity (native plugin):** clone this repo into `~/.gemini/config/plugins/seraph` (includes `plugin.json`, `mcp_config.json`, `hooks.json`, and `skills/seraph/SKILL.md`).

**Direct folder setup (any agent):**

```bash
git clone https://github.com/SaiStyles/Seraph.git
cd Seraph
export SERAPH_DATA_DIR=~/SeraphLife
```

Open Seraph in your agent and tell it what you are dealing with. Private cards (`USER.md`, `life/`, `docs/`, `plans/`, `now.md`) stay in `SERAPH_DATA_DIR`, physically separated from this public repo.

---

## Example: landlord rent-increase letter in one turn

You paste a German landlord's rent-increase notice received today. Instead of guessing or forcing 20 steps of ceremony, Seraph checks `commons/` first and answers immediately:

- **Exact verified rule (`BGB § 558` & `§ 558b`, checked `2026-12-09`):** A landlord can request a rent increase only if rent has been unchanged for 15 months (notice sent no earlier than 12 months), and you have until the **end of the second month after receipt** to decide.
- **Verbatim quote matched against the saved official page (`gesetze-im-internet.de`):**
  > *"Der Vermieter kann die Zustimmung zu einer Erhöhung der Miete bis zur ortsüblichen Vergleichsmiete verlangen, wenn die Miete in dem Zeitpunkt, zu dem die Erhöhung eintreten soll, seit 15 Monaten unverändert ist."*
- **Concrete deadline & cash flow saved to `now.md` and `.ics`:** `_tools/now.py` tracks the exact consent deadline, recurring rent (`paid:` per month, multi-currency `Decimal` totals), and expiring documents — with zero model tokens required to refresh or send advance `ntfy` reminders.
- **Honest scope:** Every answer names the official link, checked date, anything still under `Not checked yet:`, and reminds you that Seraph is informational and **not legal, tax, or medical advice**.

---

## Why `commons/` stays trustworthy

- **Tamper-checked verbatim quotes:** `_tools/fetch.py` saves official pages with `SHA256` and `Text-SHA256` headers. `_tools/quotes.py` and `_tools/check.py` recompute `Text-SHA256` on every run and enforce whole-word quote matching (catching dropped negations across EN, DE, PL, and FR).
- **Verified in CI, not just by your local agent:** `.github/workflows/ci.yml` runs unit tests, quote/hash verification, link checks, and release privacy audits on every PR. `.github/workflows/verify-commons.yml` re-fetches live official URLs weekly and opens an issue if any source changes or expires.
- **Browsable static rules site:** Run `python3 -I _tools/build_site.py` (or deploy via `.github/workflows/pages.yml`) to render every rule and playbook as a searchable, shareable HTML page.

---

## Privacy: pointers, not numbers

Seraph's core privacy boundary is simple: **raw secrets never belong in an AI workspace.** Keep passport numbers, IBANs, SSNs, tax IDs, payment cards, and scans in your password manager (Bitwarden, 1Password, KeePassXC) or OS-encrypted vault. Seraph stores only dates and pointers (`vault-ref: Bitwarden > Main Bank`) and drafts letters with `[FILL: IBAN — from your password manager]`.

As a seatbelt for cooperative agents, `_tools/check.py` blocks accidental writes of raw personal IDs inside Seraph / `SERAPH_DATA_DIR` while staying quiet in unrelated coding repos. Read [SECURITY.md](SECURITY.md) for the honest threat model.

---

## Go deeper

- [ARCHITECTURE.md](ARCHITECTURE.md) — state machine, hooks, local stdio MCP (`uv run --no-project --with mcp`), `.ics` / `ntfy` reminders, `age` backups, and evals
- [SECURITY.md](SECURITY.md) — honest threat model, prompt-injection posture, and SSRF protections
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to add verified rules, country-reviewer policy, and local test commands
- [commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md) — official publisher attribution and copyright posture

## Why the name

In Isaiah 6, a seraph touches Isaiah's lips with a live coal to burn away falsehood before a word is spoken, then steps back so he can answer freely. Seraph aims to do the same for life admin: verify the exact rule, guard what is private, and leave the decisions in your hands.

---

**Not legal, tax, or medical advice.** Rules in `commons/` are informational references tied to the official links and `checked:` dates shown on each card. **MIT License** (code, templates, and playbooks; third-party government texts remain governed by their publishers' terms in [commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md)). Built on [ICM](https://github.com/RinDig/icm-architect).
