# tests - known-answer questions for research and verify

One job: prove that research finds the official rule and verify quotes it right.

## Inputs
- Working (this run): `questions.md`
- Reference (every run): `../_shared/sources-policy.md`

Do NOT load: `life/`, `docs/`, `plans/`, `rules/`, `USER.md`.

## Process
1. Point `SERAPH_DATA_DIR` at a new scratch folder, so nothing lands in the user's own `rules/`. For each question in `questions.md`, run the `02_rules` stage there as if it came from intake, in a scratch plan.
2. Compare the verified claim with the known answer and its source.
3. Write `results-<YYYY-MM-DD>.md`: one line per question, `pass` or `fail: <why>`, and the tokens used if the agent reports them.
4. Delete the scratch folder.

## Outputs
- `results-<YYYY-MM-DD>.md` -> this folder

## Check
A person reads the failures. A question whose known answer has itself changed gets updated, with the new source and date.
