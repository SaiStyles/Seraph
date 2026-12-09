# Seraph - the plan pipeline

| Stage | Job | Plan `status:` while it runs |
|---|---|---|
| `01_intake` | understand the moment, size it, risk it | `intake` |
| `02_research` | fetch sources, propose candidate claims | `researching` |
| `03_verify` | prove each claim against its quote | `verifying` |
| `04_plan` | turn verified claims into steps | `planning` |
| `05_guide` | walk the user through each step | `active` |

A finished plan has `status: done` and moves to `_archive/plans/`. What it changed in the user's life stays in `life/` and `docs/`.

Each stage's own `CONTEXT.md` holds its inputs, outputs and check. A plan is a copy of `_templates/plan/` in `plans/<yyyy-mm-slug>/` (for example `plans/2027-01-used-car-se/`). Which stages a plan runs depends on its size: [_shared/size-and-risk.md](_shared/size-and-risk.md). Verify is never skipped: a rule reaches the user only as a verified claim, or labelled "not checked".

## Status on disk

- A plan's status is the `status:` line in its own `CONTEXT.md`. `plans/_index.md` is rebuilt by `python3 -I _tools/now.py`. [R-GEN-01]
- A stage is complete when its `output/` holds its artifact and any `check.md` there says `pass`. [R-STATUS-01]
- Steps carry `status:` and `due:`; `now.md` is generated from them by `python3 -I _tools/now.py`.

## The commons

- `commons/` is a shared shelf of verified rules: each plan's verify stage adds to it, and later plans read it as reference. It is the one place a run writes outside its own plan, on purpose: a rule proved once is reused by every plan and every user.
