# commons - verified rules about the world, shared by everyone

One job: hold every rule Seraph has proved, so no one researches the same rule twice.

It is public: it holds rules from official sources, never people.

| Folder | What it holds |
|---|---|
| `sources/raw/` | official pages as fetched by `_tools/fetch.py`, one file per page, never edited |
| `claims/<cc>/` | one claim card per rule, from `_templates/claim.md`; `<cc>` is the lowercase country code, `xx` for no country. Each folder's `_index.md` is generated locally and not committed |
| `playbooks/<cc>/` | one playbook per common life moment, from `_templates/playbook.md`: first questions to ask, hidden traps/knock-ons, draft templates, and links to verified claims |
| `_meta/keep-out.txt` | the user's details that must never appear here; private, not in git. Setup now writes this list to `keep-out.txt` in the data folder, and the checks read both |

## Rules
- Plans link to claims and playbooks; `commons/` never links to plans or to `life/`, `docs/` or `USER.md`.
- A claim is usable only while it is `verified` and today is before its `expires:`. After that, verify it again before using it, whatever its index line says.

## Check
`python3 -I _tools/quotes.py commons` exits 0; it also fails on any keep-out phrase outside `sources/raw/` and `_meta/`.
