# 02_research - fetch sources, propose claims

One job: find the sources that answer the questions, save their words, and propose the claims they support.

## Inputs
- Working (this run): `../01_intake/output/questions.md`
- Reference (every run): `../../../_shared/sources-policy.md`
- Reference (if it exists): `../../../commons/claims/<cc>/_index.md` for each country in the plan's `where:`, and `xx` for rules with no country; then only the claims in it that match a question

Do NOT load: `../01_intake/output/intake.md`, `life/`, `docs/`, `USER.md`, other plans. This stage reads the web; it must not hold the user's private facts.

## Process
1. If `questions.md` is missing, stop and say so.
2. Rebuild the claims index for each country first: `python3 -I _tools/index.py commons/claims/<cc>`.
3. For each question, look in that index. A claim that is `verified` and not past its `expires:` is reused: list it, do not research it again.
4. For the rest, nearest deadline first, search with general queries only. Rank sources by `sources-policy.md`; where an agency applies the law, find its own guidance too, as it often decides the case.
5. Save every rank 1 or 2 page before quoting it: `python3 -I _tools/fetch.py <url> <key> "<publisher>"`. Check the final URL it prints.
6. Write `output/findings.md`. For each question: the candidate claims, each one general sentence, then its supporting line and a link to the raw source, like this:
   ```
   - A newborn must be registered within N days.
     "verbatim line from the page" (skatteverket-newborn)
     [skatteverket-newborn](../../../../commons/sources/raw/skatteverket-newborn.md)
   ```
   Rank 3 notes go under their question as dated links, marked as opinion. Questions no source answered are listed as open.
7. Run `python3 -I _tools/links.py`.

## Outputs
- `findings.md` -> `output/`
- `check.md` -> `output/`
- new raw sources -> `../../../commons/sources/raw/`

## Check
`python3 -I _tools/links.py` exits 0, so every source a candidate claim cites exists. Write `check.md` beside `findings.md`: first line `pass`, or `fail: <why>`. A fail stops the plan here. Then set `status: verifying` in `../CONTEXT.md`.
