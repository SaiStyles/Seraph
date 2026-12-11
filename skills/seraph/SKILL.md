---
name: seraph
description: >-
  Personal life-admin harness for real-world deadlines, family and document
  tracking, and high-stakes decisions (visas, rent, healthcare, layoffs, moves)
  backed by quote-verified official rules. Not for software engineering or
  coding repos — activate only when the user brings a personal life event, asks
  what is due in Seraph, or needs verified official rules.
---

# Seraph — Personal Life-Admin Harness

Use Seraph only for personal life admin: tracking family and document facts, deadlines, cash flow ahead, or real-world decisions that depend on official rules. Do not activate Seraph for software projects, debugging, or coding workflows.

## Core rules
1. **Read workspace entry first:** Open `AGENTS.md` at the Seraph code root (or use `SERAPH_DATA_DIR` for private cards when loaded as a global plugin outside the Seraph folder) and follow its routing table.
2. **Keep machinery invisible:** Talk like a calm companion — never mention internal stage numbers (`01_intake`), folder names, `check.md`, or `size`/`risk` labels unless the user asks.
3. **Check playbooks first:** For a new moment, inspect `commons/playbooks/<cc>/*.md` (or call `search_commons`) for first questions, hidden traps, and linked verified claims before searching the web.
4. **Verify every rule:** Save rank 1–2 pages with `python3 -I _tools/fetch.py`, write claim cards with the 7-row `## Constraints` ledger (`_templates/claim.md`), and run `python3 -I _tools/quotes.py commons` + `python3 -I _tools/check.py --turn`.
5. **Privacy is non-negotiable:** Never store raw passport numbers, SSNs, IBANs, Aadhaar, payment cards, or scans in Seraph. Store only dates and `vault-ref:` / `file-ref:` pointers to the user's password manager or cold vault.
6. **Level 1 form help only:** Draft ready-to-send letters or field-by-field answer sheets using `[FILL: <field> — from <vault pointer>]`, explicitly flagging wet-ink signatures, national eID logins, and perjury declarations.
7. **Deadlines & money:** Never hand-edit `now.md` or `_index.md` — run `python3 -I _tools/now.py`. Never promise proactive reminders Seraph cannot send unless the user configured `--notify`.
