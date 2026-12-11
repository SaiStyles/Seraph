# 04_plan - turn verified claims into the user's plan

One job: decide, with the user, what to do and in what order. Full-size plans only.

## Inputs
- Working (this run): `../01_intake/output/intake.md`
- Working (this run): `../03_verify/output/verified.md`, and the claim cards it links
- Reference (every run): `../../../USER.md`
- Reference (every run): `../../../_shared/size-and-risk.md`
- Reference (only the cards listed under `uses:` in `../CONTEXT.md`): those cards

Do NOT load: `commons/sources/raw/`, other plans (their slugs in `depends-on:` are enough), cards not listed under `uses:`.

## Process
1. If `verified.md` is missing or its `check.md` is not `pass`, stop and say so.
2. Lay out the options where there is a choice (which car, which area of Bali), each with its trade-offs and the claims behind them, and how each touches the user's other open plans (their titles in `../../_index.md`: money, dates, people).
3. Order the steps. Give a step a `due:` date only where a verified claim or the user sets one; link that claim. If a verified claim says documents must stay valid for some months after the dates (passport validity on entry), set `docs-valid-months:` in `../CONTEXT.md` to that number and `docs-valid-from:` to `starts` or `ends`, whichever day the rule counts from.
4. Apply the risk level: for `high`, add the safety steps the research found.
5. Write `output/plan.md`: the choice the user made, the steps in order with dates, and what is still open.

## Outputs
- `plan.md` -> `output/`

## Check
The user reads `plan.md` and approves it, or edits it in place. Then set `status: active` in `../CONTEXT.md`.
