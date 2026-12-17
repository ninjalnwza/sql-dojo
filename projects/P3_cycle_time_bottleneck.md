# Project 3: Cycle time and the bottleneck

**Start after Level 6.** Skills: LAG, durations, percentiles, running totals, UNION ALL event streams. About 2 to 3 hours. This is the analysis an industrial engineer gets asked for most.

## The request

> "The line feels slower every month. Where is the time going, is it getting worse, and what should we look at first?" (Production manager)

## Steps

1. **Is it slower?** Cycle time of Completed lots (`created_at` to the OQA `end_time`), by the month the lot was created: lots, average, P50 and P90 in days.
2. **Where does the time go?** For Completed lots, the average queue hours and average process hours at each step, and each step's queue as a share of total cycle time. The queue before TEST runs from `created_at`; before every other step it runs from the previous step's `end_time`.
3. **Is the worst queue growing?** Average wait in front of that step by month of arrival.
4. **Do Hot lots really jump the queue?** Average queue hours per step for Hot and Normal lots, side by side.
5. **Is it machine capacity?** For the bottleneck step: processing hours per month against the hours its working stations have (stations x 24 x days in the month).
6. **How big is the pile?** Lots waiting in front of the bottleneck at the end of each day in June 2026. Build an event stream: +1 when a lot leaves the previous step, -1 when it starts the bottleneck step, then a running total.

## Checkpoints

- Step 1: the average rises from about 2.4 to 2.6 days in mid 2025 to about 3.0 to 3.1 days in spring 2026. P90 rises from about 4 to about 5.7 days: the tail grows faster than the average.
- Step 2: one step's queue is 53.7% of all cycle time (average 36.2 hours waiting for 2.3 hours of work).
- Step 3: the wait in front of it grows from about 26 to 29 hours in 2025 to about 42 hours by April to June 2026.
- Step 4: Hot lots wait roughly a third as long as Normal lots at every step.
- Step 5: utilisation of the stations stays under 20% in every month.
- Step 6: between 17 and 37 lots are waiting at the end of each June day.

## Think about step 5

A queue of a day and a half in front of stations that are busy less than a fifth of the time. Machine hours are not the constraint, so adding a station would not fix it. What else could create that queue (staffing per shift, batching, release rules, lots waiting for something that is not in the data)? Which of those could you test with the tables you have, and which need data you do not have?

Being clear about what the data cannot tell you is part of the deliverable. Note for honesty: this dataset is generated, and its waits were drawn from distributions rather than produced by a capacity model, so do not expect it to obey queueing theory. Real fab data will.

## Deliver

`projects/my_work/P3.sql` and a one-page note: the finding, the evidence (three numbers at most), what you would investigate next and what data you would ask for.

## Review yourself

- Is every `LAG` partitioned by lot?
- Did you measure the queue for lots still waiting, or only for lots that already got through? What does leaving them out do to the most recent month?
- Do queue plus process hours over all steps add up to the cycle time from step 1? Check it for one lot by hand.

## Stretch

- Which FVI stations or shifts start the lots that waited longest?
- Does the wait depend on lot size or package?
- Export the step 6 result and compare its shape with the queue in your simulation model.

Reference: `projects/solutions/P3_cycle_time_bottleneck_solution.sql`.
