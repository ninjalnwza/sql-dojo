# SQL patterns worth knowing by heart

These twenty patterns cover the large majority of analytical SQL. The drills train each one; this page is for looking up, not for learning. If you can write all of them cold, you are past most working analysts.

## Order of evaluation

`FROM / JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT (window functions) -> DISTINCT -> ORDER BY -> LIMIT`

## Filtering

```sql
-- half-open date range (works for dates and timestamps)
WHERE ts >= '2026-03-01' AND ts < '2026-04-01'

-- "not equal" that keeps NULLs
WHERE (supervisor_id <> 2 OR supervisor_id IS NULL)
```

## Aggregation

```sql
-- conditional aggregation: several filtered numbers in one pass
SELECT grp,
       COUNT(*)                                         AS n,
       SUM(CASE WHEN cond THEN 1 ELSE 0 END)            AS n_cond,
       100.0 * SUM(CASE WHEN cond THEN 1 ELSE 0 END) / COUNT(*) AS pct_cond
FROM t GROUP BY grp;

-- a rate is a ratio of sums, never an average of ratios
100.0 * SUM(qty_out) / SUM(qty_in)

-- pivot: one CASE per column
SELECT family,
       SUM(CASE WHEN step_id = 1 THEN qty END) AS test_qty,
       SUM(CASE WHEN step_id = 2 THEN qty END) AS fvi_qty
FROM t GROUP BY family;
```

## Joins

```sql
-- anti-join: rows with no partner
SELECT a.* FROM a LEFT JOIN b ON b.a_id = a.id WHERE b.a_id IS NULL;
SELECT a.* FROM a WHERE NOT EXISTS (SELECT 1 FROM b WHERE b.a_id = a.id);

-- keep all of a, count matches in a period: filter goes in ON
SELECT a.id, COUNT(b.id)
FROM a LEFT JOIN b ON b.a_id = a.id AND b.ts >= '2026-06-01'
GROUP BY a.id;

-- aggregate before joining (prevents fan-out)
WITH child AS (SELECT parent_id, SUM(x) AS x FROM child_table GROUP BY parent_id)
SELECT p.*, COALESCE(c.x, 0) FROM parent p LEFT JOIN child c ON c.parent_id = p.id;

-- interval overlap
ON a.start_time < b.end_time AND a.end_time > b.start_time
```

## Window functions

```sql
-- top N per group / latest row per key
WITH r AS (
  SELECT t.*, ROW_NUMBER() OVER (PARTITION BY key ORDER BY ts DESC) AS rn FROM t
)
SELECT * FROM r WHERE rn = 1;

-- previous row
LAG(x) OVER (PARTITION BY key ORDER BY ts)

-- share of total
100.0 * x / SUM(x) OVER ()            -- or OVER (PARTITION BY grp)

-- running total
SUM(x) OVER (PARTITION BY grp ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)

-- moving average over the last 7 rows
AVG(x) OVER (ORDER BY d ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)

-- compare each row with its group
x - AVG(x) OVER (PARTITION BY grp)
```

## Analysis shapes

```sql
-- two-level aggregation
WITH per_order AS (SELECT order_id, COUNT(*) AS n FROM lots GROUP BY order_id)
SELECT AVG(n) FROM per_order;

-- first event per entity (cohorts)
SELECT entity, MIN(event_date) AS first_date FROM events GROUP BY entity;

-- present in all N periods
GROUP BY entity HAVING COUNT(DISTINCT period) = N

-- gaps and islands (consecutive days)
WITH f AS (
  SELECT day, julianday(day) - ROW_NUMBER() OVER (ORDER BY day) AS grp FROM days WHERE qualifies
)
SELECT MIN(day), MAX(day), COUNT(*) FROM f GROUP BY grp;

-- percentile that works everywhere
WITH r AS (SELECT x, CUME_DIST() OVER (ORDER BY x) AS cd FROM t)
SELECT MIN(CASE WHEN cd >= 0.9 THEN x END) AS p90 FROM r;

-- Pareto / ABC
running_sum / SUM(x) OVER ()  ->  CASE WHEN share <= 80 THEN 'A' WHEN share <= 95 THEN 'B' ELSE 'C' END
```

## Cleaning

```sql
REPLACE(UPPER(TRIM(label)), '_', '-')                                 -- standardise a label
COALESCE(CAST(NULLIF(NULLIF(TRIM(txt), ''), 'N/A') AS INTEGER), 0)    -- text to number with a default
x / NULLIF(y, 0)                                                      -- safe division
SELECT key, COUNT(*) FROM t GROUP BY key HAVING COUNT(*) > 1;         -- is the key unique?
```

## Before you send any number

1. State the grain of the result: one row per what?
2. State the business rule in words.
3. Check the row count after every join.
4. Reconcile the headline against a simple independent query.
5. Decide what happened to NULLs and to unfinished periods.
