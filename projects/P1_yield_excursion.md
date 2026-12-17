# Project 1: The yield excursion

**Start after Level 3.** Skills: filters, conditional aggregation, joins, weekly buckets (hint given). About 90 minutes.

## The request

> "TEST yield looked soft in spring 2026 and nobody raised it at the time. Was it real? Where was it, when did it start and stop, what failed, and how many units did it cost us?" (Quality engineering)

Nobody will hand you the query list. Turning a vague question into five precise ones is the skill this project trains. Write down your own plan before reading the steps below.

## Steps

1. **Is it real?** Monthly TEST yield (`step_id` 1, finished rows, by the month the step started). Which month is lowest, and by how much?
2. **Is it the product?** For the worst month, compare each family's yield with its yield in all other months, side by side in one query.
3. **Is it the machine?** Yield by tester for the worst month.
4. **When exactly?** For the suspect tester, weekly yield against all other testers combined, February to May 2026. Week bucket: `DATE(start_time, 'weekday 0', '-6 days')`.
5. **What failed?** Inside the excursion window, the share of each defect code on the suspect tester next to the share on the other testers.
6. **What did it cost?** Units rejected on the suspect tester beyond what the other testers' reject rate would predict for the same volume.

## Checkpoints

Use these to know you are on track, not to reverse-engineer the query.

- Step 1: the lowest month is 2026-03 at 94.85%. The dip is under one point: easy to miss at this level.
- Step 3: one tester is at 88.18% in March while the rest sit between 94.9% and 96.3%.
- Step 4: the bad weeks start on 2026-03-02 and the last clearly bad week starts on 2026-04-13.
- Step 6: with the window 2026-03-01 to 2026-04-15, about 12,700 excess rejects on 180,500 units tested.

## Deliver

Save `projects/my_work/P1.sql` with one commented query per step, and write five sentences a manager could read: what happened, where, when, what failed, what it cost. If a sentence has no number in it, rewrite it.

## Review yourself

- Did every yield use `SUM(qty_out) / SUM(qty_in)` on finished rows, not an average of row yields?
- Did you check a second explanation (product mix) before blaming the machine?
- Step 4 has one more low week in May. Is that the excursion returning or noise? How many lots is it based on? Add the lot count to your query before you answer.

## Stretch

- Were particular products hit harder on that tester, or all of them equally?
- Did the lots tested on that machine during the window also fail more at FVI later?

Reference: `projects/solutions/P1_yield_excursion_solution.sql`. Open it only after you have your own answer.
