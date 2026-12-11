# 01_intake - understand, size and risk the moment

One job: turn what the user said into a brief, and into general questions the research can act on without seeing anything private.

## Inputs
- Working (this run): what the user just said, in the chat. This breaks the "inputs are paths" rule on purpose: the request starts in conversation, and step 1 saves it to a file.
- Reference (every run): `../../../USER.md`
- Reference (every run): `../../../_shared/size-and-risk.md`
- Reference (every run): `../../../_shared/voice.md`
- Reference (only the cards this moment touches): `../../../life/people/<slug>.md`, `../../../life/places/<slug>.md`, `../../../docs/<slug>.md`
- Reference (if any exist for the country): list `../../../commons/playbooks/<cc>/*.md`, then open only the one matching playbook

Do NOT load: other plans, `commons/claims/`, `commons/sources/raw/`, cards this moment does not touch.

## Process
1. If the moment is urgent, first tell the user the immediate steps, per Urgent moments in `size-and-risk.md`. If a tight deadline matches a non-expired `status: verified` claim already in `commons/claims/`, use the Fast path in `size-and-risk.md` to answer immediately with the exact quote, official link, and `checked:` date, then record the step and run `now.py`.
2. Write the user's request, in their words, at the top of `output/intake.md`. A side question they raise ("can she get Irish citizenship?") goes into `questions.md` too, or stays listed as open.
3. Read only the cards the moment touches. List them under `uses:` in `../CONTEXT.md`, as paths from the workspace root. List `commons/playbooks/<cc>/*.md` and, if a matching playbook exists, read it for its first questions and traps.
4. Ask what is missing, a few questions at a time: where (countries), when, who is involved (and whether the user may act for them), budget, constraints, what done looks like, and the knock-on changes this kind of event usually brings (address, tax, benefits). Follow up what their words hint at about someone's health, capacity or money ("she gets confused"). Do not ask what a card already answers. When the moment has real dates (a trip, a move, a first day at work), write them as `starts:`/`ends:` in `../CONTEXT.md` and list the document cards it needs (passports, visas, insurance) in `uses:`, so `now.py` can warn about clashes.
5. Propose a size and a risk from `size-and-risk.md`, each with one line of why.
6. If another open plan must happen first (a passport renewal before a trip), add its slug to `depends-on:` in `../CONTEXT.md`.
7. Write `output/intake.md`: the request, the answers, `where`, `when`, the cards used, and the proposed size and risk.
8. Write `output/questions.md`: the questions research must answer, as general questions with no names, numbers or addresses ("visa rules for Indian citizens visiting Indonesia for 3 days", not "can Priya go to Bali").

## Outputs
- `intake.md` -> `output/`
- `questions.md` -> `output/`

## Check
The user confirms, in plain words ("I'll check the rules on X and Y first, OK?"; never the labels `size` or `risk`), what will be researched, or corrects it. Then set `size:`, `risk:`, `where:` and `status: researching` in `../CONTEXT.md`.
