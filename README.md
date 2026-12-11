<p align="center">
  <img src="assets/seraph-banner.png" alt="Seraph" width="760">
</p>

# Seraph

> **Your AI finally knows your life.**
> Remembers your people and papers, watches your dates and money, and never guesses the rules.

Seraph gives the AI agent you already use (Claude Code, Antigravity, Codex CLI, OpenCode) a memory for life outside your code: trips, moves, leases, jobs, a new baby, a parent in hospital, documents that quietly expire. Everything it learns lives in plain files in a hidden folder on your own disk (`~/.seraph`), so next week's chat starts where this one ended, in whichever agent you use.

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

That is real output from `_tools/now.py` on made-up plans, with the links taken out. The six months come from the entry rule the trip plan was checked against, not from the model's memory. It also flags a plan that starts before the plan it depends on is done, and a document that runs out before or during a plan.

---

## What it does

**Remembers.** People, places and documents each get one small card. Every fact says where it came from and when, and lives in one card only. When a fact changes (you move, a child is born, you renew a passport), Seraph lists the plans that relied on the old one so nothing goes stale quietly.

**Plans the big moments.** Each moment gets its own folder and goes through three steps, each ending at a check: ask what matters; find the rules and prove every quote against the official page; then agree dated steps and walk through them one at a time. Risky moments (health, safety, travel somewhere remote) get extra care. When a deadline is urgent and the rule is already verified, you get the answer in one turn.

**Watches.** `now.md` is your front page: clashes, overdue and upcoming deadlines, plans waiting to start, money going out in the next month (recurring rent and bills, tracked per payment, totalled per currency), documents about to expire, and facts due for a re-check. A plain script rebuilds it from your cards, so it costs no model tokens. It can feed your calendar (`.ics`) and push reminders to your phone (`ntfy`), and one cron line keeps it fresh:

```bash
0 8 * * * python3 -I ~/Seraph/_tools/now.py --notify https://ntfy.sh/<your-topic>
```

**Never guesses the rules.** Nothing ships pre-written. When a plan needs an official rule, your agent finds the official page, saves it, and quotes it word for word, with the link and the date it was checked. Each rule is kept in your own folder and reused by your later plans until it expires, then checked again.

**Works in your agent, not another app.** It installs as a Claude Code plugin or an Antigravity plugin, or works as a plain folder for any agent that reads `AGENTS.md`. A local MCP server gives agents nine tools to read and write cards, search the rules, and check their own work.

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
```

Then open your agent and say what is going on. The first time, Seraph asks a few questions about you.

However you install it, your files are saved in `~/.seraph`, which updates and fresh clones never touch. To keep them somewhere else (an encrypted drive, say), set `SERAPH_DATA_DIR`. To see where they are, ask your agent, or run `python3 -I _tools/now.py --where` in the Seraph folder.

---

## Why you can trust the rules

When a plan depends on an official rule (a notice period, a visa limit, a registration deadline), Seraph does not answer from memory. It looks for a rule your earlier plans already proved and that has not expired. Otherwise it researches one: it finds the official page, saves a copy, and writes the rule with the exact words quoted from it, the link and the date it was checked. Anything it could not check, it tells you.

- `_tools/quotes.py` matches every quote word for word against the saved source, and the saved source against its hash.
- Before a plan relies on a rule, a reviewer who did not write it (a fresh session or a second model; you, for high-risk plans) checks that the quote says what the rule says.
- Every rule has an expiry date picked by how fast that kind of fact changes, and `now.md` flags a rule a plan still relies on once it expires.

## Privacy: pointers, not numbers

Passport numbers, IBANs, tax IDs and scans stay in your password manager. Cards hold only dates and pointers like `vault-ref: Bitwarden > Passport`, and letters are drafted with `[FILL: IBAN]` gaps. `_tools/check.py` refuses any bank or card number on its way into a file that can be published, nudges the agent if one lands in your private cards, and stays quiet in your other repos. Your cards are plain files, so any backup tool you trust works. [SECURITY.md](SECURITY.md) says plainly what it does not protect against.

---

## Go deeper

- [AGENTS.md](AGENTS.md): how the workspace is laid out, the map every agent reads first
- [SECURITY.md](SECURITY.md): threat model, prompt injection, what the quote check does and does not prove
- [CONTRIBUTING.md](CONTRIBUTING.md): changing Seraph and running the tests

## Why the name

In Isaiah 6, a seraph touches the prophet's lips with a live coal to burn away what is false, then steps back and leaves the answer to him. Seraph tries to do the same: get the facts right, keep what is private private, and leave the decisions to you.

---

**Not legal, tax or medical advice.** Rules are references tied to the official links and `checked:` dates on each card. **MIT License**. Built on [ICM](https://github.com/RinDig/icm-architect).
