<div align="center">

<img src="assets/seraph-banner.png" alt="Seraph" width="760">

# Seraph

### **Your AI finally knows your life.**

*Remembers your people and papers. Watches your dates and money. Never guesses the rules.*

<p>
  <img src="https://img.shields.io/badge/version-3.0.0-C2410C?style=for-the-badge" alt="Version 3.0.0">
  <img src="https://img.shields.io/badge/architecture-Pure%20ICM-B45309?style=for-the-badge" alt="Pure ICM">
  <img src="https://img.shields.io/badge/core-Python%20Stdlib-15803D?style=for-the-badge" alt="Zero Dependencies">
  <img src="https://img.shields.io/badge/data-%7E%2F.seraph-1D4ED8?style=for-the-badge" alt="Local Data Folder">
  <img src="https://img.shields.io/badge/license-MIT-334155?style=for-the-badge" alt="MIT License">
</p>

<p>
  <a href="#what-it-catches">What It Catches</a> &nbsp;·&nbsp;
  <a href="#what-it-does">What It Does</a> &nbsp;·&nbsp;
  <a href="#how-it-works">How It Works</a> &nbsp;·&nbsp;
  <a href="#install">Install</a> &nbsp;·&nbsp;
  <a href="#why-you-can-trust-the-rules">Trust &amp; Privacy</a> &nbsp;·&nbsp;
  <a href="#why-the-name">Why the Name</a>
</p>

</div>

---

Every time life gets heavy (a move across cities, a rent increase, a parent in hospital, a passport quietly running out), you open a chat window and explain your whole situation from scratch. By next week, the chat has forgotten. Worse, when you ask about a legal deadline or a visa rule, it answers with smooth confidence from memory.

**Seraph gives the AI agent you already use** (Claude Code, Antigravity, Codex CLI, OpenCode) **a permanent memory for life outside your code.** Everything it learns sits in plain markdown files inside `~/.seraph` on your own disk, so next month's conversation picks up right where today's ended, in whichever agent you open.

> [!IMPORTANT]
> Seraph is for real life, not software projects. When installed globally, its hooks stay quiet in your coding repos and wake up only for your private life folder.

---

## What it catches

Imagine telling your agent about a trip in March. A week later, in a completely different chat, you mention moving flats that same month. You never ask it to cross-check the two.

Seraph does it automatically every time it refreshes `now.md`:

```markdown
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

That is real output from `_tools/now.py` on sample plans (with links trimmed for readability). That six-month passport requirement came from the official entry rule the trip plan verified earlier, never from a guess. Seraph also flags when a plan is about to start before the plan it depends on has finished, or when a document runs out before or during a trip.

---

## What it does

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>◆ Remembers</h3>
      People, places, and documents each get one small markdown card in <code>~/.seraph</code>. Every fact records where it came from and when, and lives in one card only. When something changes (you move, a child is born, you renew a passport), run <code>now.py --changed</code> and Seraph lists every open plan that relied on the old fact.
    </td>
    <td width="50%" valign="top">
      <h3>◈ Plans the big moments</h3>
      Each life event gets its own folder and moves through three clear stages: ask what matters, fetch and prove the official rules, then agree on dated steps and walk them one by one. High-risk moments (health, safety, remote travel) get extra checks; urgent deadlines with an already-verified rule answer in a single turn.
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <h3>◷ Watches (at zero token cost)</h3>
      <code>now.md</code> is your daily front page: clashes, overdue and upcoming deadlines, plans waiting to start, recurring bills and multi-currency cash flow (tracked per payment via <code>paid:</code>), expiring documents, and rules due for a re-check. A plain stdlib script rebuilds it, exports <code>.ics</code> calendars, and pushes phone alerts via <code>ntfy</code>.
    </td>
    <td width="50%" valign="top">
      <h3>✓ Never guesses the rules</h3>
      Seraph ships zero pre-written rules that quietly go stale. When your plan needs a law, fee, or deadline, your agent fetches the official page, saves it under <code>~/.seraph/rules/</code>, quotes it word for word with the link and checked date, and reuses that proven card in future plans until it expires.
    </td>
  </tr>
</table>

One cron line keeps `now.md` fresh and pings your phone before deadlines sneak up:

```bash
0 8 * * * python3 -I ~/Seraph/_tools/now.py --notify https://ntfy.sh/<your-topic>
```

---

## How it works

Seraph is built on pure [ICM (Interpretable Context Methodology)](https://github.com/RinDig/icm-architect): the folder structure *is* the orchestration. Every stage loads only the cards it needs, writes plain files you can open and edit, and stops at a check before moving on.

```mermaid
flowchart LR
    U(["You bring a life event"]) --> S1["01_intake\nBrief, risk & general questions"]
    S1 -->|"You confirm"| S2["02_rules\nFetch official pages & prove quotes"]
    S2 -->|"Independent check.md = pass"| S3["03_steps\nDated steps, drafts & walk-through"]
    S2 -.->|"Saves verified claims"| R[("~/.seraph/rules/\nReused until expiry")]
    R -.->|"Checked first next time"| S2
    S3 --> N["now.md + .ics + ntfy\nClashes, dates & money"]

    style U fill:#1F2937,stroke:#94A3B8,color:#F8FAFC
    style S1 fill:#7C2D12,stroke:#F59E0B,color:#F8FAFC
    style S2 fill:#1E3A5F,stroke:#38BDF8,color:#F8FAFC
    style S3 fill:#14532D,stroke:#4ADE80,color:#F8FAFC
    style R fill:#312E81,stroke:#A78BFA,color:#F8FAFC
    style N fill:#0F172A,stroke:#F97316,color:#F8FAFC
```

Notice the privacy firewall built into the middle stage: `02_rules` reads only general questions (for example, *"visa rules for Indian citizens visiting Japan for 3 days"*). It never loads `USER.md`, `life/`, or `docs/` while searching the web.

<details>
<summary><strong>Peek inside: what lives in the repo vs. <code>~/.seraph</code></strong></summary>

<br>

| Location | What lives there | Shared or private? |
|---|---|---|
| `AGENTS.md`, `CONTEXT.md` | Tiny routing entry (55 lines) and 3-stage pipeline map | Public factory |
| `_shared/`, `_templates/`, `_meta/` | Shared policies (voice, privacy, risk, sources) and copyable starters | Public factory |
| `_tools/` | Zero-dependency Python stdlib scripts (`now.py`, `check.py`, `quotes.py`, `fetch.py`, `links.py`, `index.py`) | Public factory |
| `doors/mcp_server.py` | Optional local stdio MCP server (9 tools for cards, rules, and checks) | Public adapter |
| `~/.seraph/USER.md`, `life/`, `docs/` | Your preferences, people, places, and document expiry pointers | **Private (your disk only)** |
| `~/.seraph/plans/`, `rules/`, `now.md` | Active plans, your verified rules with saved official snapshots, and your front page | **Private (your disk only)** |

</details>

---

## Install

Works inside the agent you already pay for. No extra app, no account, no cloud database.

**Claude Code (one line):**

```text
/plugin install seraph --marketplace SaiStyles/Seraph
```

**Antigravity (native plugin):**

```bash
git clone https://github.com/SaiStyles/Seraph.git ~/.gemini/config/plugins/seraph
```

**Any agent that reads `AGENTS.md` (Codex CLI, OpenCode, Gemini CLI, etc.):**

```bash
git clone https://github.com/SaiStyles/Seraph.git
cd Seraph
```

Open your agent and just start talking. There is no setup questionnaire or onboarding form: Seraph picks up your preferences, people, places, and document dates passively as you talk, saving them quietly into `~/.seraph` with a one-line receipt.

> [!TIP]
> **Your files stay safe across updates.** However you install Seraph, your private cards live in `~/.seraph`, so plugin updates and fresh clones never touch them. Want them on an encrypted drive instead? Set `SERAPH_DATA_DIR`. Run `python3 -I _tools/now.py --where` anytime to see the active path.

---

## Why you can trust the rules

When a plan depends on an official rule (a tenancy notice period, a visa validity window, a hospital care allowance), Seraph checks `~/.seraph/rules/` for a verified, non-expired claim first. If none exists, your agent fetches the official page with `_tools/fetch.py`, saves the text alongside its `SHA256` and `Text-SHA256` hashes, and quotes the exact sentence.

- **Exact quote + tamper check:** `_tools/quotes.py` verifies every quote word for word against the saved page (catching dropped negations across EN, DE, PL, and FR) and recomputes `Text-SHA256` so post-fetch edits fail immediately.
- **Second pair of eyes:** Before a plan relies on a new rule, a reviewer who did not write it (a fresh session or a second model; you directly for high-risk plans) checks that the quote actually supports what the rule says, then writes `pass` or `fail` in `check.md`.
- **Built-in expiry:** Every rule gets an `expires:` date based on how fast that kind of rule changes, and `now.md` flags any expired rule an open plan still leans on. Anything still unchecked is grouped openly under `Not checked yet:`.

---

## Privacy: pointers, not numbers

Seraph takes a simple stand: **raw secrets never belong in an AI workspace.**

Passport numbers, IBANs, tax IDs, payment cards, and document scans stay in your password manager (Bitwarden, 1Password, KeePassXC) or OS-encrypted vault. Your Seraph cards hold only dates and pointers like `vault-ref: Bitwarden > Passport`, and every drafted letter leaves clean `[FILL: IBAN]` gaps for you to paste yourself.

- `_tools/check.py` refuses bank, card, or private-key writes headed into any publishable file, warns you if one accidentally lands in your private cards, and stays silent in your coding repos.
- Because `~/.seraph` is just plain markdown, OS full-disk encryption (FileVault, BitLocker, LUKS2), Cryptomator, or any backup tool you already trust works out of the box.

> [!CAUTION]
> Local hooks and scripts are seatbelts for a cooperative agent, not a sandbox against a hostile one with shell access. Read [SECURITY.md](SECURITY.md) for the full, honest threat model.

---

## Go deeper

| Document | What you will find inside |
|---|---|
| [AGENTS.md](AGENTS.md) | The 55-line workspace map every agent reads first |
| [CONTEXT.md](CONTEXT.md) | The three-stage plan pipeline and how status lives on disk |
| [SECURITY.md](SECURITY.md) | Honest threat model, prompt-injection posture, and what quote checks prove |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to improve contracts or scripts and run the test suite |

---

## Why the name

In **Isaiah 6**, a seraph carries a live coal from the altar to touch the prophet's lips, burning away what is false before a word is spoken, then steps back and leaves the answer to him.

Seraph tries to work the same way: prove the exact facts, guard what is private, line up the colliding dates, and leave the decisions in your hands.

---

> [!NOTE]
> **Not legal, tax, or medical advice.** Rules saved in `~/.seraph/rules/` are informational references tied to the official links and `checked:` dates on each card. Confirm critical deadlines directly with the authority or a qualified professional.

<div align="center">
  <sub>MIT License · Built on <a href="https://github.com/RinDig/icm-architect">ICM (Interpretable Context Methodology)</a></sub>
</div>
