# Level 3: Join

**After this level** you can answer questions that span tables: yield by product family, revenue by customer segment, defects by package. This is where SQL starts to beat a spreadsheet.

## Read the schema as a map

Facts (things that happen) point at dimensions (things that describe):

```
defects -> lot_steps -> lots -> products
                 |         \--> orders -> customers
                 |--> steps
                 |--> equipment
                 \--> operators -> operators (supervisor)
downtime -> equipment          shipments -> orders
```

To label a measure, walk along the arrows from the table that holds the measure to the table that holds the label.

```sql
SELECT p.family,
       ROUND(100.0 * SUM(ls.qty_out) / SUM(ls.qty_in), 2) AS yield_pct
FROM   lot_steps ls
JOIN   lots l     ON l.lot_id = ls.lot_id
JOIN   products p ON p.product_id = l.product_id
WHERE  ls.step_id = 1 AND ls.qty_out IS NOT NULL
GROUP BY p.family;
```

Start `FROM` the table whose grain you are measuring. Every arrow above is many-to-one, so following arrows never duplicates your rows.

## The two joins that matter

- `JOIN` (inner): keep only rows that have a match.
- `LEFT JOIN`: keep every row of the left table; unmatched rows get NULLs on the right.

**Anti-join** (what is missing?):

```sql
SELECT p.part_number
FROM   products p
LEFT JOIN lots l ON l.product_id = p.product_id
WHERE  l.lot_id IS NULL;        -- no lot ever built
```

## Traps

1. **Fan-out.** Joining *against* an arrow (orders to shipments) repeats the order once per shipment. `SUM(o.qty_ordered)` is then too big. Level 4 fixes it; for now, notice when it happens.
2. **A WHERE on the right table cancels a LEFT JOIN.** Unmatched rows have NULLs there, fail the test and vanish. Put that condition in `ON`.
3. **COUNT(*) after a LEFT JOIN** counts the unmatched row as 1. Use `COUNT(right_table.key)`.
4. **Check your row count.** After every join ask: should the number of rows have changed? If it changed and you did not expect it, the key is not unique.

## Self-join

A table joined to itself with two aliases, when a row points at another row of the same table:

```sql
SELECT o.full_name AS operator_name, s.full_name AS supervisor_name
FROM   operators o
JOIN   operators s ON s.operator_id = o.supervisor_id;
```
