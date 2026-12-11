<p align="center">
  <img src="assets/seraph-banner.png" alt="Seraph" width="760">
</p>

# Seraph

> **Your AI finally knows your life.**
> Remembers your people and papers, watches your dates and money, and never guesses the rules.

Seraph turns the AI agent you already use (Claude Code, Antigravity, Codex CLI, OpenCode) into a companion for everything outside your code: trips, moves, leases, new jobs, a new baby, expiring documents. It keeps what it learns about your life in plain files on your own disk, so next week's chat starts where this one ended.

---

## What it catches

You tell your agent about a trip in March and, a week later, about moving flat the same month. Nobody asked it to compare them. Seraph does, every time it refreshes `now.md`:

```text
## Clashes to sort out

- Your passport expires 2027-06-20, but Spring trip abroad needs it valid
  until 2027-09-24 (6 months after it ends on 2027-03-24).
- Move to the new flat (2027-03-01 to 2027-03-15) overlaps
  Spring trip abroad (2027-03-10 to 2027-03-24): check they fit together.
- Pay the moving company balance (Move to the new flat) is due 2027-03-12,
  during Spring trip abroad (2027-03-10 to 2027-03-24).

## Due in the next 30 days

- 2026-12-31 Give notice on the old flat
```

That is real output from `_tools/now.py` on made-up plans. The six months come from the entry rule the trip plan was checked against, not from the model's memory. It also flags a plan that starts before the plan it depends on is done, and a document that runs out before or during a plan. Refreshing costs no model tokens, and the same dates can go to your calendar (`.ics`) or your phone (`ntfy`).

---

## Install

**Claude Code:**

```text
/plugin install seraph --marketplace SaiStyles/Seraph
```

**Antigravity:** clone this repo into `~/.gemini/config/plugins/seraph`.

**Any agent, as a folder:**

```bash
git clone https://github.com/SaiStyles/Seraph.git
cd Seraph
export SERAPH_DATA_DIR=~/SeraphLife
```

Open it in your agent and say what is going on. The first time, Seraph asks a few questions about you and saves the answers.

---

## How it remembers

- **Cards, not chat history.** People, places and documents each get one small Markdown file in `life/` and `docs/`. Every fact says where it came from and when, and lives in one card only.
- **One folder per moment.** A trip or a move becomes a plan in `plans/`, worked from first questions to a checklist with due dates.
- **`now.md` is the front page.** What is clashing, overdue, due soon, costing money or expiring, rebuilt by a script from the cards.
- **Yours, on your disk.** Private folders live in `SERAPH_DATA_DIR`, apart from this public repo.

## Why you can trust the rules

When a plan depends on an official rule (a notice period, a visa limit, a registration deadline), Seraph does not answer from memory. It looks for a claim in `commons/`, the shared library of rules, where each one carries the official link, the exact words quoted from the saved page, and the date it was checked. If there is no claim yet, it researches one the same way and tells you what it has not checked.

- `_tools/quotes.py` matches every quote word for word against the saved source, and the saved source against its hash.
- On pull requests, CI re-fetches the official pages that changed and fails if a quote is no longer there. A weekly job re-fetches every source and opens an issue when a page drifts or a rule expires.
- `python3 -I _tools/build_site.py` renders the library as a browsable site.

## Privacy: pointers, not numbers

Passport numbers, IBANs, tax IDs and scans stay in your password manager. Cards hold only dates and pointers like `vault-ref: Bitwarden > Passport`, and letters are drafted with `[FILL: IBAN]` gaps. A hook (`_tools/check.py`) stops a cooperative agent from writing raw IDs into Seraph by accident, and stays quiet in your other repos. [SECURITY.md](SECURITY.md) says plainly what it does not protect against.

---

## Go deeper

- [ARCHITECTURE.md](ARCHITECTURE.md): stages, hooks, the local MCP server, reminders, backups and evals
- [SECURITY.md](SECURITY.md): threat model, prompt injection, what CI does and does not check
- [CONTRIBUTING.md](CONTRIBUTING.md): adding a verified rule or a playbook, and running the tests
- [commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md): attribution and copyright for official texts

## Why the name

In Isaiah 6, a seraph touches the prophet's lips with a live coal to burn away what is false, then steps back and leaves the answer to him. Seraph tries to do the same: get the facts right, keep what is private private, and leave the decisions to you.

---

**Not legal, tax or medical advice.** Rules in `commons/` are references tied to the official links and `checked:` dates on each card. **MIT License** for code, templates and playbooks; official texts stay under their publishers' terms ([commons/SOURCES-NOTICE.md](commons/SOURCES-NOTICE.md)). Built on [ICM](https://github.com/RinDig/icm-architect).
