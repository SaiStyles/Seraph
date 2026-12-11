# Seraph - the plan pipeline

| Stage | Job | Plan `status:` while it runs |
|---|---|---|
| `01_intake` | understand the moment, risk it, write the questions | `intake` |
| `02_rules` | find, save and prove the rules that answer them | `researching` |
| `03_steps` | agree dated steps, then walk them one at a time | `planning`, then `active` once approved |

A finished plan has `status: done` and moves to `_archive/plans/`. What it changed in the user's life stays in `life/` and `docs/`.

A plan is a copy of `_templates/plan/` in `plans/<yyyy-mm-slug>/` (for example `plans/2027-01-used-car-se/`); each stage's own `CONTEXT.md` holds its inputs, outputs and check. Every plan runs all three: an urgent one moves through them fast, per [_shared/risk.md](_shared/risk.md). `02_rules` is never skipped: a rule reaches the user only as a verified claim, or labelled "not checked".

## Status on disk

- A plan's status is the `status:` line in its own `CONTEXT.md`. `plans/_index.md` is rebuilt by `python3 -I _tools/now.py`. [R-GEN-01]
- `02_rules` is complete when its `check.md` says `pass`; `03_steps` when the user approved the step cards in its `output/`. [R-STATUS-01]
- Steps carry `status:` and `due:`; `now.md` is generated from them by `python3 -I _tools/now.py`.

## Rules

`rules/` in the data folder holds every rule the user's plans have proved. It starts empty: nothing ships pre-written. `02_rules` adds to it and every later plan reads it first. It is the one place a run writes outside its own plan, on purpose: a rule proved once is reused by every later plan, until it expires.
