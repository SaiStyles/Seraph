# 03_verify - prove each claim against its source

One job: turn candidate claims into dated claim cards in `commons/` whose quotes match their sources and say what the claims say.

## Inputs
- Working (this run): `../02_research/output/findings.md`
- Reference (every run): `../../../_templates/claim.md`
- Reference (every run): `../../../_shared/sources-policy.md` (Freshness)
- Reference (every run): `../../../_shared/privacy.md`

Do NOT load: `commons/sources/raw/` (open a raw page only to copy again a quote that failed), `life/`, `docs/`, `USER.md`, other plans.

## Process
1. If `findings.md` is missing or its `check.md` is not `pass`, stop and say so.
2. For each candidate claim, copy `_templates/claim.md` to `commons/claims/<cc>/<authority>-<topic>.md` (`<cc>` lowercase; `xx` for no country), or update the existing card. State the rule as one general sentence; fill `source-id:` (ELI URI or dated official URI where available), `source-kind:` (label `agency-guidance` as agency practice), `## Constraints` (each non-`none` row citing its verbatim clause), and `## In their words` with the whole supporting sentence `"verbatim sentence" (key)`. Keep dated amounts/periods in `## Values`. Set `checked:` to today and `expires:` per Freshness.
3. Run `python3 -I _tools/quotes.py commons` and `python3 -I _tools/check.py --turn`. Fix any failed quote or unquoted constraint by copying again from the raw source; never edit the raw source.
4. Run `grep -rliwFf commons/_meta/keep-out.txt commons/sources/raw`. Any file it lists holds the user's details: delete it and fetch a page that does not.
5. Run `python3 -I _tools/index.py commons/claims/<cc>` for each country you touched.
6. Write `output/verified.md`: one line per question, linking the claim cards that answer it, and the questions still open.

## Outputs
- claim cards -> `../../../commons/claims/<cc>/`
- `verified.md` -> `output/`
- `check.md` -> `output/`

## Check
A reviewer who did not write the claims reads only the claim cards, batched per saved source page: rule sentence, `## Constraints` ledger, and `## In their words`. Use a fresh agent session or a second model; for `high` risk, the user. For each claim they check every constraint row (subject, conditions, numbers, modality/defaults, nearby exceptions, scope, and whether each quote names its subject): if any row lacks a supporting quote, the claim is `disputed`. They set `status: verified` or `status: disputed` on each card, and write `check.md` beside `verified.md`: first line `pass` (every claim the plan relies on is verified, steps 3 and 4 came back clean) or `fail: <why>`, then one line per claim with the verdict and why. A fail stops the plan here. Then set `status: planning` (full) or `status: active` (quick, small) in `../CONTEXT.md`.
