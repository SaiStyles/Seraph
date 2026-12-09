# 05_guide - walk the user through each step

One job: turn the plan into step cards and walk the user through them, one at a time.

## Inputs
- Working (this run): `../04_plan/output/plan.md` (full), or `../03_verify/output/verified.md` (quick, small)
- Working (this run): `output/steps/` (the step cards so far)
- Reference (every run): `../../../_templates/step.md`
- Reference (every run): `../../../_shared/voice.md`
- Reference (only when a step needs it): the `life/` or `docs/` card that step names

Do NOT load: `commons/sources/raw/`, other plans, cards no step names.

## Process
1. If the input for this size is missing, stop and say so. A new question the verified claims don't answer goes into `questions.md`, and 02 and 03 run again for it alone.
2. The first time: copy `_templates/step.md` once per step to `output/steps/NN-<slug>.md`, with `due:`, `blocked-by:` and `claims:` filled. Each open question in `verified.md` becomes a step too: ask the user to paste the official page, or name who can answer it. Then run `python3 -I _tools/now.py` and show the user the next 30 days of `now.md`, all plans together so clashes show, and say asking "what's due?" shows it again; never promise a reminder Seraph cannot send. [R-VOICE-01]
3. Each time after: tell the user the next `todo` step whose blockers are done: what to do, what to bring (the doc card/pointer, never the raw number), what is at stake in money or time, and why, citing its claims with their checked dates. For any letter, email, call, portal, or PDF form, offer a copy-ready draft or field-by-field answer sheet using `[FILL: <field> — from <vault pointer>]` for sensitive IDs, and explicitly flag wet-ink signatures, national eID logins, or penalty-of-perjury declarations.
4. When the user says a step is done, set `status: done`. If doing it changed a life fact (a new address, a new child, a new document), update that card in `life/` or `docs/`.
5. Run `python3 -I _tools/now.py`.

## Outputs
- step cards -> `output/steps/`
- updated cards -> `../../../life/`, `../../../docs/`

## Check
The user confirms each step as done. When every step is `done` or `skipped`, set `status: done` in `../CONTEXT.md` and move the plan folder to `_archive/plans/`.
