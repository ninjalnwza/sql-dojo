# Level 5: Window functions

**After this level** you can rank, compare a row with the previous row, keep the latest record per key, and compute running totals and moving averages. Most "advanced SQL" questions are one of the six patterns below.

## Anatomy

```sql
function(...) OVER (
    PARTITION BY lot_id        -- which rows belong together (optional)
    ORDER BY step_id           -- their sequence (needed for ranking, LAG, running totals)
    ROWS BETWEEN ...           -- how far the window reaches (optional)
)
```

`GROUP BY` collapses rows. A window function keeps every row and adds a column.

## The six patterns

| Need | Pattern |
|---|---|
| top N per group | `ROW_NUMBER() OVER (PARTITION BY grp ORDER BY val DESC)`, then keep `rn <= N` |
| latest row per key | `ROW_NUMBER() OVER (PARTITION BY key ORDER BY ts DESC)`, then keep `rn = 1` |
| previous / next row | `LAG(x) OVER (PARTITION BY key ORDER BY ts)`, `LEAD(x) OVER (...)` |
| share of total | `100.0 * x / SUM(x) OVER ()` or `OVER (PARTITION BY grp)` |
| running total | `SUM(x) OVER (ORDER BY d ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)` |
| moving average | `AVG(x) OVER (ORDER BY d ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)` |

## You cannot filter on a window function in the same SELECT

Window functions are computed in the SELECT step, after WHERE. So compute in a CTE, filter outside:

```sql
WITH r AS (
    SELECT family, part_number, unit_price,
           ROW_NUMBER() OVER (PARTITION BY family ORDER BY unit_price DESC, part_number) AS rn
    FROM   products
)
SELECT family, part_number, unit_price
FROM   r
WHERE  rn <= 2;
```

The same ordering fact has a second consequence: a WHERE in the query removes rows *before* the window sees them. A moving average "for June" must be computed over all days first and filtered to June in an outer query.

## Traps

1. **Ties.** `ROW_NUMBER` gives 1, 2, 3 (arbitrary among ties unless you add a tie-breaker). `RANK` gives 1, 1, 3. `DENSE_RANK` gives 1, 1, 2.
2. **The default frame.** With `ORDER BY` and no frame, the window is `RANGE ... CURRENT ROW`, which lumps tied rows together. For a running total write `ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW`.
3. **Forgetting PARTITION BY.** `LAG(end_time) OVER (ORDER BY step_id)` reaches into another lot. Partition by the entity.
4. **ROWS counts rows, not time.** A 7-row frame is 7 days only if every day has exactly one row.

## The usual pipeline

join -> aggregate to the grain you need -> window -> filter. One CTE per stage.
