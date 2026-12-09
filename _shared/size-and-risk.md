# Size and risk - how intake classifies a moment

## Size

| Size | When | Stages |
|---|---|---|
| `quick` | urgent, or a single question answered in one sitting | 01, 02, 03, 05 |
| `small` | a few steps and one or two deadlines | 01, 02, 03, 05 |
| `full` | many steps, choices to compare, or longer than a month | 01 to 05 |

A stage a size skips stays in the plan folder, unused, its `output/` empty.

## Urgent moments come first

When something has just happened (an accident, a loss, a danger), the user's immediate duties and safety come before any research. Before intake, tell them the few things to do right now (stay safe, do not leave the scene, take photos, call the emergency number), marked once as "not checked". Then finish intake as soon as the user can answer, run the stages, and correct anything verify does not confirm.

## Risk

| Risk | When | What it adds |
|---|---|---|
| `low` | money or time at stake, nothing worse | a person's check can be one line ("looks right?") in chat; scripted checks still run |
| `med` | legal deadlines, large sums, health paperwork | every deadline gets a step with `due:`; the steps name who to call and what to do if it goes wrong (small plans have no `04_plan`, so the steps carry it) |
| `high` | physical danger, remote travel, anything where a wrong answer can hurt someone | the plan includes the safety steps research found (who knows where you are, emergency numbers, what to do if things go wrong); weather and closures are checked again on the day; the user reads each claim's quote at the verify check |
