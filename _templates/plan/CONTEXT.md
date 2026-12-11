---
type: plan
title: "{What this moment is, in a few words}"
description: "{One line: what the user wants to get done}"
status: intake
size: "{quick | small | full}"
risk: "{low | med | high}"
where: []
opened: "{YYYY-MM-DD}"
starts: none
ends: none
docs-valid-months: 0
docs-valid-from: ends
uses: []
depends-on: []
---

# {Plan title}

{One sentence: what done looks like for the user.}

The stages run in order; this plan's `size:` says which ones run (see `../../CONTEXT.md`). Each stage's `CONTEXT.md` holds its inputs, outputs and check.

- `uses:` lists the cards in `life/` and `docs/` this plan reads, as paths from the workspace root.
- `depends-on:` lists other plans that must reach a step first, by slug.
- `starts:` / `ends:` are the moment's real dates when it has them (trip, move, first day at work), else `none`. `now.py` uses them to spot clashes: a document in `uses:` that runs out, a deadline from another plan that falls inside these dates, overlapping plans.
- `docs-valid-months:` and `docs-valid-from:` say how long documents must stay valid, taken from a verified rule; cite that claim in `uses:`. Read the rule for which day it counts from: "six months after arrival" is `6` and `starts`, "three months after departure" is `3` and `ends`. `0` when no rule asks for it.
