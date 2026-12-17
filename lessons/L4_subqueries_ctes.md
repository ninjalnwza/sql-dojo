# Level 4: Subqueries and CTEs

**After this level** you can break a hard question into steps, and you stop getting wrong totals from joins. This is the level that separates "can write SQL" from "can be trusted with a report".

## CTE: name each step

```sql
WITH shipped AS (                       -- step 1: one row per order
    SELECT order_id, SUM(qty_shipped) AS qty_shipped
    FROM   shipments
    GROUP BY order_id
)
SELECT c.region,                        -- step 2: one row per region
       SUM(o.qty_ordered)              AS total_ordered,
       SUM(COALESCE(s.qty_shipped, 0)) AS total_shipped
FROM   orders o
JOIN   customers c    ON c.customer_id = o.customer_id
LEFT JOIN shipped s   ON s.order_id = o.order_id
GROUP BY c.region;
```

Write the grain of every CTE as a comment. If each CTE has a clear grain, the joins between them are obvious and safe.

## The rule that prevents wrong totals

**Aggregate before you join.** When a parent has several children (an order has several shipments and several lots), collapse each child table to one row per parent key in its own CTE, then join. Joining first multiplies rows.

## Subqueries in a filter

| Question | Pattern |
|---|---|
| compare with one overall number | `WHERE unit_price > (SELECT AVG(unit_price) FROM products)` |
| has at least one match | `WHERE c.customer_id IN (SELECT customer_id FROM orders WHERE ...)` |
| has no match | `WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND ...)` |

Use `NOT EXISTS`, not `NOT IN`: one NULL in a `NOT IN` list makes the whole filter return nothing.

## Two levels of aggregation

"Average number of lots per order" needs a count per order, then an average of those counts. Aggregates cannot be nested, so the first level goes in a CTE.

## Compare each group with the whole

A CTE that returns one row can be attached to every row with `CROSS JOIN`:

```sql
WITH fleet AS (SELECT 100.0 * SUM(qty_out) / SUM(qty_in) AS y FROM lot_steps WHERE step_id = 1)
SELECT t.equip_id, t.yield_pct - fleet.y AS gap
FROM   per_tester t
CROSS JOIN fleet;
```

## UNION ALL

Stacks result sets with the same columns. Use it to turn start/end columns into a single stream of events. Plain `UNION` also removes duplicates; reach for it only when you mean that.

## Working method

Build the query one CTE at a time. Run `SELECT * FROM step1 LIMIT 20` and check the grain and a few values before writing step 2. This is the fastest way to write correct SQL, and it is how experienced analysts work.
