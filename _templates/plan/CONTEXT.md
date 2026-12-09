---
type: plan
title: "{What this moment is, in a few words}"
description: "{One line: what the user wants to get done}"
status: intake
size: "{quick | small | full}"
risk: "{low | med | high}"
where: []
opened: "{YYYY-MM-DD}"
uses: []
depends-on: []
---

# {Plan title}

{One sentence: what done looks like for the user.}

The stages run in order; this plan's `size:` says which ones run (see `../../CONTEXT.md`). Each stage's `CONTEXT.md` holds its inputs, outputs and check.

- `uses:` lists the cards in `life/` and `docs/` this plan reads, as paths from the workspace root.
- `depends-on:` lists other plans that must reach a step first, by slug.
