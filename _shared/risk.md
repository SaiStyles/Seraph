# Risk - urgent moments, the fast path, and how careful to be

## Urgent moments come first

When something has just happened (an accident, a loss, a danger), the user's immediate duties and safety come before any research. Before intake, tell them the few things to do right now (stay safe, do not leave the scene, take photos, call the emergency number), marked once as "not checked". Then finish intake as soon as the user can answer, run the stages, and correct anything the rules stage does not confirm.

## Fast path: a tight deadline and a verified rule already in `commons/`

When the user arrives with a time-sensitive deadline (a rent-increase notice, a tenancy deadline, an expiring visa) **and** a matching `status: verified` claim that has not expired is already in `commons/claims/`, do not stall behind intake:

1. Answer in the first reply from that claim: the rule, the exact line from `## In their words`, the official link and `checked:` date, the concrete deadline, and a brief "not legal advice" note.
2. Put anything not yet checked under one `Not checked yet:` line.
3. In the same turn, or right after the user confirms, save the plan and the step card and run `python3 -I _tools/now.py` so the deadline lands in `now.md`; then run the stages only for what is still unchecked.

## Risk

| Risk | When | What it adds |
|---|---|---|
| `low` | money or time at stake, nothing worse | a person's check can be one line ("looks right?") in chat; scripted checks still run |
| `med` | legal deadlines, large sums, health paperwork | every deadline gets a step with `due:`; the steps name who to call and what to do if it goes wrong |
| `high` | physical danger, remote travel, anything where a wrong answer can hurt someone | the steps include the safety steps research found (who knows where you are, emergency numbers, what to do if things go wrong); weather and closures are checked again on the day; the user reviews each claim's quote |
