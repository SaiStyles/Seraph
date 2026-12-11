# 01_intake - understand and risk the moment

One job: turn what the user said into a brief, and into general questions research can answer without seeing anything private.

## Inputs
- Working (this run): what the user just said, in the chat. This breaks the "inputs are paths" rule on purpose: the request starts in conversation, and step 2 saves it to a file.
- Reference (every run): `../../../USER.md`
- Reference (every run): `../../../_shared/risk.md`
- Reference (only the cards this moment touches): `../../../life/people/<slug>.md`, `../../../life/places/<slug>.md`, `../../../docs/<slug>.md`
- Reference (if one matches): list `../../../commons/playbooks/<cc>/*.md`, then open only the matching playbook

Do NOT load: other plans, `commons/claims/`, `commons/sources/raw/`, cards this moment does not touch.

## Process
1. If the moment is urgent, follow Urgent moments and the Fast path in `risk.md` first.
2. Write the user's request, in their words, at the top of `output/intake.md`.
3. Read only the cards the moment touches and list them under `uses:` in `../CONTEXT.md`. If a playbook matches, take its first questions and traps.
4. Ask what is missing, a few questions at a time: where, when, who is involved (and whether the user may act for them), budget, constraints, what done looks like, and the knock-on changes this kind of event brings (address, tax, benefits). Follow up what their words hint at about someone's health, capacity or money. Never ask what a card already answers.
5. Write real dates as `starts:`/`ends:` in `../CONTEXT.md`, add the document cards the moment needs to `uses:`, and add any plan that must happen first to `depends-on:`.
6. Propose a risk level from `risk.md`, with one line of why.
7. Write `output/intake.md` (the request, the answers, where, when, the cards used, the proposed risk) and `output/questions.md`: the questions research must answer, general, with no names, numbers or addresses ("visa rules for Indian citizens visiting Japan for 3 days", not "can Priya go to Tokyo"). A side question the user raised goes in too.

## Outputs
- `intake.md`, `questions.md` -> `output/`

## Check
The user confirms in plain words what will be researched ("I'll check the rules on X and Y first, OK?"), or corrects it. Then set `risk:`, `where:` and `status: researching` in `../CONTEXT.md`.
