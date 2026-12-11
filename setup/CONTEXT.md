# setup - first run for a new user

One job: create the user's private files, once, in the data folder (`python3 -I _tools/now.py --where` prints it; `~/.seraph` by default). Every `USER.md`, `life/`, `docs/`, `plans/` and `keep-out.txt` below means that folder.

## Inputs
- Reference (every run): `../_templates/user.md`, `../_templates/person.md`, `../_templates/place.md`
- Reference (every run): `../_shared/privacy.md`

Do NOT load: `commons/`, `tests/`, `reports/`, `research_notes/`.

## Process
1. If `USER.md` exists in the data folder, stop: setup has run.
2. Ask, a few at a time: what to call them, their language, how they like to be talked to, what they care about, where they live now and since when, their citizenship(s), and who their close people are.
3. Copy `../_templates/user.md` to `USER.md` and fill it.
4. Copy `../_templates/person.md` to `life/people/me.md`, and once per close person the user names. Copy `../_templates/place.md` to `life/places/home.md`.
5. Write `keep-out.txt`: every name, surname and nickname from the cards (each form of each word), the street address, email, phone number, birth dates and employer, one per line.
6. Create empty `docs/` and `plans/`. Tell the user once, in plain words, where their files are saved and that `SERAPH_DATA_DIR` can move them (to an encrypted drive, say). Recommend printing `../_templates/emergency-sheet.md` to keep offline.
7. If the data folder is inside a git repo, run `git status --short` there: none of the private files above may appear. If one does, fix `.gitignore` before anything else.

## Outputs
- In the data folder: `USER.md`, `life/people/*.md`, `life/places/*.md`, `keep-out.txt`

## Check
The user reads `USER.md` and `life/people/me.md` and confirms them.
