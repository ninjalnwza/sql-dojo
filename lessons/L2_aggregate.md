# Level 2: Aggregate

**After this level** you can turn thousands of rows into the handful of numbers a report needs: counts, totals, averages and rates per group.

## One idea: the grain

Before you write a GROUP BY query, finish this sentence out loud: **"one row per ___"**. Whatever fills the blank is your GROUP BY. Everything else in SELECT must be inside an aggregate function.

```sql
SELECT   status, priority,              -- the grain: one row per status and priority
         COUNT(*)       AS n_lots,
         SUM(start_qty) AS total_qty
FROM     lots
WHERE    created_at >= '2026-01-01'     -- filters rows, before grouping
GROUP BY status, priority
HAVING   COUNT(*) > 10                  -- filters groups, after aggregation
ORDER BY status, priority;
```

## The pattern worth the most: conditional aggregation

A `CASE` inside an aggregate lets one query produce several differently filtered numbers side by side.

```sql
SELECT strftime('%Y-%m', order_date) AS month,
       COUNT(*)                                              AS n_orders,
       SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS n_cancelled,
       ROUND(100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancel_pct
FROM   orders
GROUP BY strftime('%Y-%m', order_date);
```

This replaces "run the query three times with different filters and paste into Excel".

## Traps

1. **Three different counts.** `COUNT(*)` counts rows, `COUNT(col)` skips NULLs, `COUNT(DISTINCT col)` counts different values. Decide which question you are asking.
2. **Integer division.** `SUM(qty_out) / SUM(qty_in)` is 0 when both are integers. Write `100.0 * SUM(qty_out) / SUM(qty_in)`.
3. **Averaging percentages.** The average of per-lot yields is not the yield. For any rate use `SUM(numerator) / SUM(denominator)`.
4. **WHERE vs HAVING.** A condition on a single row goes in WHERE. A condition on a total goes in HAVING.
5. **Aggregates ignore NULL.** `AVG(x)` divides by the number of non-NULL values. `SUM` over zero rows is NULL, not 0.

## SQLite spellings used here

- Month bucket: `strftime('%Y-%m', date_col)`
- Duration in days: `julianday(end_time) - julianday(start_time)` (times 24 for hours)

Other databases spell these differently (see `cheatsheets/dialects.md`); the query shape is identical.
