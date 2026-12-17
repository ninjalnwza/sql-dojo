# Project 4: Equipment reliability

**Start after Level 7.** Skills: LAG per machine, pivot, interval arithmetic, CASE on time of day, joins to dimension tables. About 2 hours.

## The request

> "Maintenance has budget to overhaul three machines this year. Which three, and what would we gain?" (Maintenance lead)

## Steps

Use finished events only (`end_time` present) unless a step says otherwise.

1. **League table.** Per machine: number of breakdowns, total breakdown hours, MTTR (average hours per breakdown) and MTBF (average days between the starts of consecutive breakdowns). Show the eight machines with the most breakdowns.
2. **Availability.** Per machine over the whole year (365 days from 2025-07-01): planned hours down, unplanned hours down, availability % = 1 - all downtime hours / calendar hours. Show the eight lowest.
3. **Where do the hours go?** A pivot: one row per step, one column per downtime reason, hours in the cells.
4. **Longest quiet run.** Per machine, the longest time in days from the end of one breakdown to the start of the next. Show the five shortest "longest runs".
5. **When do they fail?** Breakdowns and MTTR by shift of the start time (A 07:00 to 14:59, B 15:00 to 22:59, C 23:00 to 06:59).
6. **What is it worth?** Unplanned downtime hours by step, times the step's `std_uph`, as units of capacity lost.
7. **Right now.** Which machines are down at this moment (no `end_time`), and for how long so far, taking 2026-06-30 23:59:59 as now?

## Checkpoints

- Step 1: three machines have 35 or more breakdowns (44, 36 and 35); the fourth has 22. Their MTBF is about 8 to 10.5 days against 16 or more for the rest.
- Step 2: the lowest availability is 96.59%. Note which machines are low because of planned work, not breakdowns.
- Step 3: TEST loses more hours to setup (829) than to breakdowns (448).
- Step 5: breakdowns are spread evenly over the shifts, but repairs take longest on shift C (3.12 hours against 2.66 on A).
- Step 6: TEST loses the most capacity, about 1.08 million units.
- Step 7: four machines are down.

## Think

The machine with the most breakdowns, the machine with the most breakdown hours and the machine with the lowest availability are three different machines. Which measure should drive the overhaul decision, and why? Would your answer change if one of them fed the bottleneck from Project 3?

## Deliver

`projects/my_work/P4.sql` and a recommendation: three machines, the measure you ranked on and the reason, and the expected gain in hours per year.

## Review yourself

- Does MTBF use `LAG` partitioned by machine? What happens to the first breakdown of each machine?
- In step 2, did machines with no downtime at all drop out of your result? Should they?
- Is "capacity lost" really lost output? Only if the machine would have been running. How would you check that against `lot_steps`?

## Stretch

- Availability per machine per month, with a 3-month moving average.
- Lot steps that overlap a breakdown on the same machine (drill 7.08): a data-quality problem or real? Quantify it.
- Did the tester from Project 1 also break down more during its yield excursion?

Reference: `projects/solutions/P4_equipment_reliability_solution.sql`.
