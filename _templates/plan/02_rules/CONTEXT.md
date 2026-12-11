# 02_rules - find, save and prove the rules

One job: answer each question with a verified claim card in `commons/`, quoted word for word from the official page.

## Inputs
- Working (this run): `../01_intake/output/questions.md`
- Reference (every run): `../../../_shared/sources-policy.md`
- Reference (every run): `../../../_templates/claim.md`
- Reference (if it exists): `../../../commons/claims/<cc>/_index.md` for each country in the plan's `where:`, and `xx`; then only the claims in it that match a question

Do NOT load: `../01_intake/output/intake.md`, `life/`, `docs/`, `USER.md`, other plans, `commons/sources/raw/` (open a raw page only to copy a quote again). This stage reads the web; it must not hold the user's private facts.

## Process
1. If `questions.md` is missing, stop and say so.
2. Rebuild each country's index: `python3 -I _tools/index.py commons/claims/<cc>`. A claim that is `verified` and not past `expires:` answers its question: reuse it.
3. For the rest, nearest deadline first, search with general queries only and rank sources by `sources-policy.md`. Save every rank 1 or 2 page before quoting it: `python3 -I _tools/fetch.py <url> <key> "<publisher>"`, and check the final URL it prints.
4. Copy `_templates/claim.md` to `commons/claims/<cc>/<authority>-<topic>.md` per rule (or update the card that exists): one general sentence, the whole supporting sentence under `## In their words` as `"verbatim sentence" (key)`, `checked:` today, `expires:` per Freshness, `status: not checked`.
5. Run `python3 -I _tools/quotes.py commons` and `python3 -I _tools/check.py --turn`. Fix a failed quote by copying it again from the raw page, never by editing the raw page. Then run `python3 -I _tools/index.py commons/claims/<cc>` for each country you touched.
6. Write `output/rules.md`: one line per question with the claim cards that answer it; rank 3 notes under their question as dated links, marked as opinion; questions no source answered, listed as open.

## Outputs
- claim cards and saved pages -> `../../../commons/`
- `rules.md`, `check.md` -> `output/`

## Check
A reviewer who did not write the claims (a fresh session or a second model; the user, for `high` risk) reads each new claim card against its quotes: does the quote say what the sentence says, with every condition, number and exception the sentence needs? They set `status: verified` or `status: disputed` on each card, then write `check.md` beside `rules.md`: first line `pass` (every claim the plan relies on is verified and step 5 came back clean) or `fail: <why>`, then one line per claim. A fail stops the plan here. Then set `status: planning` in `../CONTEXT.md`.
