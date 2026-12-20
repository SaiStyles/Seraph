# 03_steps - agree the steps, then walk them

One job: turn the verified rules into dated steps the user approves, then guide them through one at a time.

## Inputs
- Working (this run): `../01_intake/output/intake.md`
- Working (this run): `../02_rules/output/rules.md`, and the claim cards it links
- Working (this run): `output/` (the step cards so far)
- Reference (if it exists): `../../../USER.md`
- Reference (every run): `../../../_shared/risk.md`
- Reference (every run): `../../../_shared/voice.md`
- Reference (every run): `../../../_templates/step.md`
- Reference (only the cards listed under `uses:` in `../CONTEXT.md`): those cards

Do NOT load: `rules/sources/raw/`, other plans (their titles in `../../_index.md` are enough), cards not listed under `uses:`.

## Process
1. If `rules.md` is missing or its `check.md` is not `pass`, stop and say so.
2. Where there is a choice (which car, which flat), lay out the options with their trade-offs, the claims behind them, and how each touches the user's other open plans. The user picks.
3. Copy `_templates/step.md` once per step to `output/NN-<slug>.md`, in order: `due:` only where a verified claim or the user sets one, `blocked-by:`, `claims:`. Each open question in `rules.md` becomes a step (ask the user to paste the official page, or name who can answer it). For `high` risk, add the safety steps research found. If a claim says documents must stay valid for some months, set `docs-valid-months:` and `docs-valid-from:` in `../CONTEXT.md`.
4. Run `python3 -I _tools/now.py` and show the user the steps and the next 30 days of `now.md`, all plans together so clashes show.
5. Once approved, each time: give the next `todo` step whose blockers are done: what to do, what to bring (the doc card's pointer, never the number), what is at stake, and why, citing its claims with their checked dates. For a letter, form, call or portal, offer a copy-ready draft with `[FILL: <field> — from <vault pointer>]` for sensitive IDs, and flag wet-ink signatures, national eID logins and perjury declarations.
6. When the user says a step is done, set `status: done` (a recurring step gets the date added to `paid:` instead). If it changed a life fact, update that card in `life/` or `docs/`. Run `python3 -I _tools/now.py`. A new question the claims don't answer goes back through `02_rules` alone.

## Outputs
- step cards -> `output/`
- updated cards -> `../../../life/`, `../../../docs/`

## Check
The user approves the steps, editing any card in place; then set `status: active` in `../CONTEXT.md`. A step is done only when the user says so. When every step is `done` or `skipped`, set `status: done` and move the plan folder to `_archive/plans/`.
