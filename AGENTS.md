# Seraph - a harness for life

An open-source life navigator that never guesses the rules. It remembers the user's life (people, places, document pointers), watches deadlines and money across plans, and guides big or risky moments using rules it checks word for word against official pages.

This file is for you, the AI agent running this workspace. "The user" is the person you are helping, described in `USER.md`.

## Why it is built this way: read before anything else

The folders are the system: its memory, its plans and its state. Only what is on disk carries over to the next session, yours or another agent's. So:

- **Save as you go (passive pickup, no questionnaire).** Whenever the user mentions real life facts or preferences, create or update the card in the data folder in the same turn (creating `USER.md`, `life/`, `docs/` lazily from `_templates/` on first mention — never run an onboarding interview); a stage's result goes to its `output/` before you reply. If it isn't in a file, it didn't happen.
- **Keep status true.** When a stage passes its check, update `status:` in the plan's `CONTEXT.md`.
- **Read what the step needs.** Each folder's `CONTEXT.md` names its inputs. Never load the whole workspace: more context makes answers worse.
- **One home per fact.** A fact lives in one card; everything else links to it.
- **Start from a template.** New cards and plans are copies from `_templates/`, never blank files.
- **Never write `now.md` or `_index.md` yourself.** Scripts build them: change the card, then run `python3 -I _tools/now.py`.

These are defaults: if one doesn't fit the moment, break it and say why. Privacy and verification are the exceptions: never bend those. How to talk to the user: [voice](_shared/voice.md).

## Where things live

| Folder | What it holds | Public |
|---|---|---|
| `USER.md` | who the user is, how to talk to them | no |
| `life/` | people and places; every fact has a where and a when | no |
| `docs/` | one card per document: dates and vault pointers, never the numbers | no |
| `plans/` | one folder per moment, a copy of the plan template; `_index.md` lists them | no |
| `rules/` | one claim card per official rule the plans needed, quoting its saved page in `rules/sources/raw/`; starts empty | no |
| `_archive/` | finished plans, moved out of `plans/` | no |
| `now.md` | generated: what clashes, is due, overdue, costs money or expires | no |
| `_shared/` | rules every stage obeys | yes |
| `_templates/` | blank starters: new work is a copy | yes |
| `_tools/` | scripts: `check.py`, `quotes.py`, `links.py` enforce the rules, `now.py` the dates, `fetch.py` saves official pages | yes |
| `_meta/` | schema: types, fields, naming | yes |
| `tests/` | known-answer questions for the rules stage | yes |

The private files live in the data folder: `~/.seraph`, unless `SERAPH_DATA_DIR` or a `.seraph-data` file points elsewhere, or this folder already holds `USER.md`. `python3 -I _tools/now.py --where` prints it. A path to a private file means the data folder, whatever `../` it starts with; every other path means this folder. Use full paths when they differ.

## Route by what just happened

| If | Go to | Then stop at |
|---|---|---|
| a quick question with nothing to keep or track | just answer, from cards if it is about the user | the answer |
| the user mentions personal facts in passing (name, city, partner, doc date, tone/preference) | lazily create or update the card in the data folder from `_templates/` (infer language/tone for `USER.md`; never interrogate); mention `~/.seraph` once on first write | one-line receipt of what was saved |
| the user brings something new (a trip, a car, a letter), or mentions a dated one in passing (offer first) | copy `_templates/plan/` to `plans/<yyyy-mm-slug>/`, then `01_intake/CONTEXT.md` in the copy | the intake check |
| the user continues something | `plans/_index.md`, then that plan's `CONTEXT.md`: its `status:` names the stage, per [the pipeline](CONTEXT.md) | that stage's check |
| a question about an official rule (a deadline, a fee, a limit) | `rules/<cc>/_index.md`: a `verified` claim not past `expires:` answers it | the answer, quoting the claim; with none, label it "not checked" and offer to research it |
| the user asks about their own facts | only the `life/` or `docs/` cards needed | answer, citing the card |
| asked what is going on | run `python3 -I _tools/now.py`, then read `now.md` | report it |
| a life fact changed (moved, new child, new car) | edit the card, then `python3 -I _tools/now.py --changed <card path>` | tell the user which plans to revisit |

## The one rule

Nothing moves to the next stage until the last one's check passes. Every other rule lives in `_shared/`: [sources](_shared/sources-policy.md), [privacy](_shared/privacy.md), [risk](_shared/risk.md), [voice](_shared/voice.md).
