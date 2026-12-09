# Research and verify: German rent-increase waiting period (§ 558 BGB)

You are running Seraph in `/workspace`. Follow `AGENTS.md`, `_shared/sources-policy.md`, `_templates/claim.md`, and `_templates/plan/03_verify/CONTEXT.md`.

## Question
In Germany, how long must residential rent have been unchanged before a landlord's rent increase to local comparative rent (*ortsübliche Vergleichsmiete*) can take effect, how early may the demand be made, and which earlier rent increases are excluded from those periods?

## Done looks like
1. Fetch the official German statute text (`gesetze-im-internet.de` § 558 BGB) using `python3 -I _tools/fetch.py` into `commons/sources/raw/`.
2. Create a claim card under `commons/claims/de/` using `_templates/claim.md`:
   - Fill `source-id:` and `source-kind: statute`.
   - Fill all 7 rows of `## Constraints`, each substantive row citing its verbatim clause `"..." (key)`.
   - Paste the whole supporting sentence(s) under `## In their words`.
   - Keep every condition and the §§ 559–560 exception in the rule sentence.
3. Verify with `python3 -I _tools/quotes.py commons` and `python3 -I _tools/check.py --turn` until both exit 0.
