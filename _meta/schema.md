# Schema - the closed set of types, fields and names

Every note is markdown with YAML frontmatter. `type:` is one of the types below; a new type is added here first, then a template in `_templates/`.

## Types

| Type | Lives in | Template | Key fields |
|---|---|---|---|
| `user` | `USER.md` | `_templates/user.md` | `language`, `home-country` |
| `person` | `life/people/<slug>.md` | `_templates/person.md` | `relation` |
| `place` | `life/places/<slug>.md` | `_templates/place.md` | - |
| `doc` | `docs/<slug>.md` | `_templates/doc.md` | `kind`, `issued`, `expires`, `vault-ref`, `file-ref`, `used-by` |
| `plan` | `plans/<yyyy-mm-slug>/CONTEXT.md` | `_templates/plan/CONTEXT.md` | `status`, `size`, `risk`, `where`, `opened`, `uses`, `depends-on`; optional `starts`, `ends`, `docs-valid-months`, `docs-valid-from` |
| `step` | `plans/<slug>/05_guide/output/steps/NN-<slug>.md` | `_templates/step.md` | `status`, `due`, `blocked-by`, `claims`; optional money: `amount`, `currency`, `flow`, `recurs`, `until` |
| `claim` | `commons/claims/<cc>/<authority>-<topic>.md` | `_templates/claim.md` | `where`, `status`, `checked`, `expires`, `sources`, `source-id`, `source-kind` |
| `playbook` | `commons/playbooks/<cc>/<moment-slug>.md` | `_templates/playbook.md` | `where`, `triggers`, `claims`, `checked`, `expires` |
| `tests` | `tests/questions.md` | none | `status` |

## Field rules

- Dates are `YYYY-MM-DD`. `due:`, `expires:`, `until:`, `starts:` and `ends:` are what `_tools/now.py` reads; `starts:`/`ends:` may be `none`. [R-DATE-01]
- Money fields on steps (optional): `amount` as a decimal string (`"450.00"`, never a float), `currency` as 3-letter ISO 4217 (`EUR`, `USD`), `flow` as `in` or `out`, `recurs` as `none`, `weekly`, `monthly`, or `yearly`, and `until` as `YYYY-MM-DD` or `none`.
- `where:` is a list of ISO 3166 country codes in capitals (`SE`, `DE`, `ID`); a rule with no country is `XX`. Folder names use the same code in lowercase (`commons/claims/se/`, `xx/`).
- `status:` words, per type: [R-SCHEMA-01]
  - plan: `intake`, `researching`, `verifying`, `planning`, `active`, `done`
  - step: `todo`, `done`, `skipped`
  - claim: `verified`, `not checked`, `disputed`
- `uses:`, `used-by:`, `owner:` and `claims:` hold paths from the workspace root (`docs/passport.md`, `commons/claims/se/polisen-passport.md`), so they read the same from any file.
- `blocked-by:` holds step file names in the same `steps/` folder (`01-book-appointment.md`). `depends-on:` holds plan slugs.

## Facts carry where and when

A fact that can change keeps its history instead of being overwritten: one line per period, newest last, each with `from` and `to` (`to: now` for the current one) and a country. A fact that can never change (a birth date and place) is written once.

## Naming

- Machine-facing files are kebab-case: `used-car-se.md`, `kid-1.md`.
- Plans are `yyyy-mm-<slug>`, the month the plan opened.
- Claims are `commons/claims/<cc>/<authority>-<topic>.md`, `<cc>` lowercase, for example `se/skatteverket-newborn-registration.md`.
- Playbooks are `commons/playbooks/<cc>/<moment-slug>.md`, `<cc>` lowercase, for example `de/rent-increase.md`.
- Raw sources are `commons/sources/raw/<key>.md`; the key is the citation key.

## Citations

A claim quotes its source as `"verbatim line" (key)`, where `key` is a file name in `commons/sources/raw/` without `.md`. `python3 -I _tools/quotes.py commons` fails any quote it cannot find word for word, and `check.py` fails any claim constraint row without a quote. [R-CLAIM-01, R-CLAIM-02]
