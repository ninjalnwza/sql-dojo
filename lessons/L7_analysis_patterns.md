# Level 7: Analysis patterns

**After this level** you recognise a business question as one of a small set of shapes and already know the query. Nothing here is new syntax; it is levels 1 to 6 combined.

## The patterns

| Question sounds like | Pattern |
|---|---|
| "show it as a table with one column per step / month" | **Pivot**: GROUP BY the row label, one `SUM(CASE WHEN ... END)` per column |
| "how many new customers per month" | **Cohort**: first event per entity with `MIN`, then group by that date |
| "who ordered in every month" | **For all**: `HAVING COUNT(DISTINCT month) = 12` |
| "where is everything right now" | **Current state**: latest row per entity, then count by state |
| "how many make it to each stage" | **Funnel**: `COUNT(DISTINCT entity)` per stage / count at stage 1 |
| "what is the typical and the worst case" | **Percentiles**: `CUME_DIST()` or `PERCENTILE_CONT` |
| "year to date" | **Running total per group**: `SUM(x) OVER (PARTITION BY grp ORDER BY month)` |
| "what was happening during the breakdown" | **Interval overlap**: `a.start < b.end AND a.end > b.start` |
| "how long was the longest streak" | **Gaps and islands**: `day_number - ROW_NUMBER()` is constant inside a streak |
| "which few items make up most of the total" | **Pareto / ABC**: running sum divided by grand total, then `CASE` |

## Gaps and islands, slowly

```
day         bad?  day_number  row_number  difference
2026-03-02  yes   100         1           99
2026-03-03  yes   101         2           99   <- same streak
2026-03-04  yes   102         3           99   <- same streak
2026-03-09  yes   107         4           103  <- new streak
```

Filter to the rows that qualify, number them, subtract. Rows in one unbroken run share the same difference, so `GROUP BY` it and take `MIN(day)`, `MAX(day)`, `COUNT(*)`.

## How to attack an unfamiliar question

1. **Write the answer's grain**: "one row per ___ with columns ___".
2. **Name the business rule precisely.** "On time" means last shipment on or before the due date. "Yield" means out over in for finished rows. Ambiguity here is where reports go wrong, not in the SQL.
3. **List the tables and the grain of each.** Mark any join that goes from one to many.
4. **Write one CTE per step**, checking each with `LIMIT 20`.
5. **Reconcile**: does the total match a simple `SUM` on the base table? Does the row count make sense?

Step 5 is what makes people trust your numbers. Do it every time.
