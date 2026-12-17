"""Drill bank. Each drill is graded by running the learner's SQL and the reference SQL
against the same sandbox copy of data/practice.db and comparing the result sets.

kind:
  query  (default) - compare the result of one SELECT
  script - run the learner's statements, then compare the result of `verify`
  plan   - run the learner's statements, then EXPLAIN QUERY PLAN `plan_query` must match `plan_regex`
ordered: True -> row order is graded too.
"""

LEVELS = [
    dict(id=1, name="Retrieve and filter", lesson="L1_retrieve_filter.md",
         focus="SELECT, WHERE, ORDER BY, LIMIT, DISTINCT, NULL, CASE"),
    dict(id=2, name="Aggregate", lesson="L2_aggregate.md",
         focus="GROUP BY, HAVING, COUNT variants, conditional aggregation, ratios"),
    dict(id=3, name="Join", lesson="L3_join.md",
         focus="INNER / LEFT joins, anti-joins, self-joins, join + aggregate"),
    dict(id=4, name="Subqueries and CTEs", lesson="L4_subqueries_ctes.md",
         focus="IN / EXISTS, scalar subqueries, WITH pipelines, aggregate-then-join"),
    dict(id=5, name="Window functions", lesson="L5_window_functions.md",
         focus="ROW_NUMBER, RANK, LAG, running totals, moving averages, share of total"),
    dict(id=6, name="Dates, text and cleaning", lesson="L6_dates_text_cleaning.md",
         focus="date buckets and differences, COALESCE / NULLIF, TRIM / UPPER, dedupe"),
    dict(id=7, name="Analysis patterns", lesson="L7_analysis_patterns.md",
         focus="pivot, cohort, funnel, percentiles, interval overlap, gaps and islands, ABC"),
    dict(id=8, name="Change, define, tune", lesson="L8_change_define_tune.md",
         focus="INSERT / UPDATE / DELETE, CREATE TABLE / VIEW, indexes, query plans"),
]

DRILLS = []


def D(id, title, prompt, solution, hint, explain, ordered=True, kind="query", **extra):
    DRILLS.append(dict(id=id, level=int(id.split(".")[0]), title=title, prompt=prompt.strip(),
                       solution=solution.strip(), hint=hint.strip(), explain=explain.strip(),
                       ordered=ordered, kind=kind, **extra))


# =============================================================================== LEVEL 1
D("1.01", "Filter and sort",
  "List `part_number`, `family`, `unit_price` for every product priced above 10. "
  "Most expensive first; break ties by `part_number`.",
  """
SELECT part_number, family, unit_price
FROM products
WHERE unit_price > 10
ORDER BY unit_price DESC, part_number;""",
  "WHERE keeps rows, ORDER BY sorts them. `ORDER BY a DESC, b` sorts by a descending, then b ascending.",
  "This is the skeleton of almost every query: SELECT columns FROM table WHERE condition ORDER BY keys. "
  "Without ORDER BY the database may return rows in any order.")

D("1.02", "Unique values",
  "Which package types exist in `products`? Return one column, `package`, each value once, A to Z.",
  """
SELECT DISTINCT package
FROM products
ORDER BY package;""",
  "DISTINCT goes right after SELECT.",
  "DISTINCT removes duplicate rows from the output. It applies to the whole selected row, not to one column. "
  "It is the fastest way to learn what values a column holds.")

D("1.03", "Several conditions",
  "Automotive customers located in APAC or EMEA: return `customer_name`, `region`, `country`, "
  "sorted by `customer_name`.",
  """
SELECT customer_name, region, country
FROM customers
WHERE segment = 'Automotive'
  AND region IN ('APAC', 'EMEA')
ORDER BY customer_name;""",
  "IN ('a','b') is shorthand for `= 'a' OR = 'b'`.",
  "AND binds tighter than OR. `segment = 'Automotive' AND region = 'APAC' OR region = 'EMEA'` would return every "
  "EMEA customer. Use IN, or put the OR part in parentheses.")

D("1.04", "A date range",
  "Orders placed in March 2026 with `qty_ordered` of at least 10000. Return `order_id`, `order_date`, "
  "`qty_ordered`, sorted by `order_date`, then `order_id`.",
  """
SELECT order_id, order_date, qty_ordered
FROM orders
WHERE order_date >= '2026-03-01'
  AND order_date <  '2026-04-01'
  AND qty_ordered >= 10000
ORDER BY order_date, order_id;""",
  "Dates here are text in ISO format (YYYY-MM-DD), so they compare correctly as strings.",
  "Prefer the half-open range `>= first day AND < first day of next month`. It needs no knowledge of month length "
  "and still works when the column holds a time of day, where BETWEEN ... AND '2026-03-31' silently drops most of the last day.")

D("1.05", "Pattern match",
  "Hot lots whose `lot_number` starts with `LT-2512-` (December 2025). Return `lot_number`, `start_qty`, "
  "sorted by `lot_number`.",
  """
SELECT lot_number, start_qty
FROM lots
WHERE lot_number LIKE 'LT-2512-%'
  AND priority = 'Hot'
ORDER BY lot_number;""",
  "LIKE with % (any number of characters) and _ (exactly one character).",
  "A LIKE pattern that starts with fixed text ('LT-2512-%') can use an index; one that starts with % cannot.")

D("1.06", "Missing values",
  "Build-to-stock lots have no order: their `order_id` is NULL. List `lot_number`, `created_at`, `status` "
  "for stock lots that are not Completed. Oldest first (tie: `lot_number`).",
  """
SELECT lot_number, created_at, status
FROM lots
WHERE order_id IS NULL
  AND status <> 'Completed'
ORDER BY created_at, lot_number;""",
  "`= NULL` never matches anything. Use IS NULL / IS NOT NULL.",
  "NULL means 'unknown', so any comparison with it (=, <>, <, >) is unknown too and the row is filtered out. "
  "IS NULL is the only test that works.")

D("1.07", "Computed column",
  "For each order compute `order_value` = `qty_ordered` x `unit_price`, rounded to 2 decimals. Return "
  "`order_id`, `qty_ordered`, `unit_price`, `order_value` for the 10 largest order values "
  "(ties: lower `order_id` first).",
  """
SELECT order_id, qty_ordered, unit_price,
       ROUND(qty_ordered * unit_price, 2) AS order_value
FROM orders
ORDER BY order_value DESC, order_id
LIMIT 10;""",
  "Give the expression a name with AS, sort by it, then LIMIT.",
  "ORDER BY runs after SELECT, so it can use the alias. WHERE runs before SELECT, so in standard SQL it cannot. "
  "LIMIT is TOP n in SQL Server and FETCH FIRST n ROWS ONLY in Oracle / standard SQL.")

D("1.08", "Classify with CASE",
  "Label each product with a `price_band`: 'Low' below 2, 'Mid' from 2 up to (not including) 8, 'High' at 8 "
  "and above. Return `part_number`, `unit_price`, `price_band`, sorted by `part_number`.",
  """
SELECT part_number, unit_price,
       CASE WHEN unit_price < 2 THEN 'Low'
            WHEN unit_price < 8 THEN 'Mid'
            ELSE 'High'
       END AS price_band
FROM products
ORDER BY part_number;""",
  "CASE WHEN ... THEN ... WHEN ... THEN ... ELSE ... END. Branches are tested top to bottom.",
  "CASE returns the first branch that matches, so the second test does not need `>= 2`. With no ELSE, "
  "unmatched rows get NULL. CASE is the if/else of SQL and you will use it inside aggregates constantly.")

D("1.09", "NULL in a 'not equal' filter",
  "List `full_name`, `role`, `supervisor_id` for everyone on shift A who does NOT report to supervisor 2. "
  "People with no supervisor at all must be included. Sort by `full_name`.",
  """
SELECT full_name, role, supervisor_id
FROM operators
WHERE shift = 'A'
  AND (supervisor_id <> 2 OR supervisor_id IS NULL)
ORDER BY full_name;""",
  "What does `supervisor_id <> 2` evaluate to when supervisor_id is NULL?",
  "`NULL <> 2` is unknown, not true, so the manager (no supervisor) silently disappears from a plain `<> 2` filter. "
  "Whenever you write <> or NOT IN on a nullable column, decide what should happen to the NULL rows.")

D("1.10", "Checkpoint: lots on the floor",
  "Lots still on the floor: status 'WIP' or 'On Hold', created in June 2026, `start_qty` of 2000 or more. "
  "Return `lot_number`, `status`, `priority`, `start_qty` and `created_date` (the date part of `created_at`). "
  "Largest lots first, then `lot_number`. Top 15 only.",
  """
SELECT lot_number, status, priority, start_qty,
       DATE(created_at) AS created_date
FROM lots
WHERE status IN ('WIP', 'On Hold')
  AND created_at >= '2026-06-01'
  AND created_at <  '2026-07-01'
  AND start_qty >= 2000
ORDER BY start_qty DESC, lot_number
LIMIT 15;""",
  "`created_at` holds date and time. DATE(created_at) keeps the date part. Use a half-open range for June.",
  "Everything from this level in one query. If you wrote it without looking anything up, this level is done.")

# =============================================================================== LEVEL 2
D("2.01", "Totals",
  "For orders placed in 2026 return one row: `n_orders` (how many), `total_qty` (sum of `qty_ordered`), "
  "`avg_qty` (average `qty_ordered`, 1 decimal).",
  """
SELECT COUNT(*)                  AS n_orders,
       SUM(qty_ordered)          AS total_qty,
       ROUND(AVG(qty_ordered), 1) AS avg_qty
FROM orders
WHERE order_date >= '2026-01-01'
  AND order_date <  '2027-01-01';""",
  "COUNT(*), SUM(col), AVG(col). No GROUP BY means the whole filtered table is one group.",
  "Aggregate functions collapse many rows into one value. WHERE runs first, so it decides which rows get counted.")

D("2.02", "Group by one column",
  "Per product family: `family`, `n_products`, `avg_price` (average `unit_price`, 2 decimals). "
  "Highest average price first.",
  """
SELECT family,
       COUNT(*)                  AS n_products,
       ROUND(AVG(unit_price), 2) AS avg_price
FROM products
GROUP BY family
ORDER BY avg_price DESC;""",
  "GROUP BY family makes one output row per family.",
  "Rule: every column in SELECT is either inside an aggregate or listed in GROUP BY. "
  "State the grain out loud before you write: 'one row per family'.")

D("2.03", "Three kinds of COUNT",
  "From `lots`, in one row: `n_lots` (all lots), `n_with_order` (lots that have an order), "
  "`n_orders` (how many different orders those lots serve), `n_products` (how many different products).",
  """
SELECT COUNT(*)                   AS n_lots,
       COUNT(order_id)            AS n_with_order,
       COUNT(DISTINCT order_id)   AS n_orders,
       COUNT(DISTINCT product_id) AS n_products
FROM lots;""",
  "COUNT(*) counts rows. COUNT(col) skips NULLs. COUNT(DISTINCT col) counts different non-NULL values.",
  "These three are different questions. Mixing them up is one of the most common sources of wrong numbers in reports.")

D("2.04", "Group by two columns",
  "Lots per status and priority: `status`, `priority`, `n_lots`, `total_start_qty`. Sort by `status`, `priority`.",
  """
SELECT status, priority,
       COUNT(*)       AS n_lots,
       SUM(start_qty) AS total_start_qty
FROM lots
GROUP BY status, priority
ORDER BY status, priority;""",
  "List both columns in GROUP BY.",
  "The grain is now 'one row per status and priority combination'. Combinations with no rows do not appear at all.")

D("2.05", "Filter the groups",
  "Customers with more than 100 non-cancelled orders: `customer_id`, `n_orders`. Most orders first "
  "(tie: `customer_id`).",
  """
SELECT customer_id, COUNT(*) AS n_orders
FROM orders
WHERE status <> 'Cancelled'
GROUP BY customer_id
HAVING COUNT(*) > 100
ORDER BY n_orders DESC, customer_id;""",
  "WHERE filters rows before grouping. HAVING filters groups after aggregation.",
  "WHERE cannot see COUNT(*) because the groups do not exist yet when it runs. Row conditions go in WHERE "
  "(cheaper, and they change what is counted); conditions on aggregates go in HAVING.")

D("2.06", "Conditional aggregation",
  "Per order month: `month` (as 'YYYY-MM' from `order_date`), `n_orders`, `n_cancelled`, "
  "`cancel_pct` (percent of that month's orders that were cancelled, 1 decimal). Sort by `month`.",
  """
SELECT strftime('%Y-%m', order_date) AS month,
       COUNT(*) AS n_orders,
       SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) AS n_cancelled,
       ROUND(100.0 * SUM(CASE WHEN status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS cancel_pct
FROM orders
GROUP BY strftime('%Y-%m', order_date)
ORDER BY month;""",
  "Month bucket in SQLite: strftime('%Y-%m', order_date). Count a subset with SUM(CASE WHEN ... THEN 1 ELSE 0 END).",
  "A CASE inside an aggregate lets one pass over the table produce several differently filtered numbers. "
  "This is the single most useful reporting pattern in SQL. Note the 100.0: integer / integer is integer division.")

D("2.07", "WHERE or HAVING?",
  "Total reject quantity per defect code from `defects`: `defect_code`, `total_qty`. Keep only codes whose total "
  "is at least 30000. Biggest first (tie: `defect_code`).",
  """
SELECT defect_code, SUM(qty) AS total_qty
FROM defects
GROUP BY defect_code
HAVING SUM(qty) >= 30000
ORDER BY total_qty DESC, defect_code;""",
  "The condition is about a total, so it cannot go in WHERE.",
  "`WHERE qty >= 30000` would test individual defect rows, a different question entirely.")

D("2.08", "Yield per step",
  "Yield by process step. Using finished rows of `lot_steps` (those that have a `qty_out`): `step_id`, "
  "`total_in`, `total_out`, `yield_pct` = 100 x total_out / total_in, 2 decimals. Sort by `step_id`.",
  """
SELECT step_id,
       SUM(qty_in)  AS total_in,
       SUM(qty_out) AS total_out,
       ROUND(100.0 * SUM(qty_out) / SUM(qty_in), 2) AS yield_pct
FROM lot_steps
WHERE qty_out IS NOT NULL
GROUP BY step_id
ORDER BY step_id;""",
  "If your yield shows 0, you divided an integer by an integer. Multiply by 100.0 first.",
  "SUM(qty_out) / SUM(qty_in) with integer columns truncates to 0 in SQLite, SQL Server and Postgres. "
  "Force decimal arithmetic with 100.0 * or CAST. Rows still in process are excluded so qty_in and qty_out cover the same rows.")

D("2.09", "Average of ratios vs ratio of sums",
  "Per `step_id` (finished rows only) return two different 'average yields': `avg_of_row_yields` = the average of "
  "each row's own yield %, and `overall_yield` = 100 x total out / total in. Both 2 decimals. Sort by `step_id`.",
  """
SELECT step_id,
       ROUND(AVG(100.0 * qty_out / qty_in), 2)      AS avg_of_row_yields,
       ROUND(100.0 * SUM(qty_out) / SUM(qty_in), 2) AS overall_yield
FROM lot_steps
WHERE qty_out IS NOT NULL
GROUP BY step_id
ORDER BY step_id;""",
  "AVG(ratio per row) versus SUM(numerator) / SUM(denominator).",
  "They differ because the first gives a 500-unit lot the same weight as a 5000-unit lot. For yield, cost per unit, "
  "rates and percentages you almost always want the ratio of sums. Never average pre-computed percentages.")

D("2.10", "Checkpoint: downtime by reason",
  "Downtime by reason, finished events only (`end_time` present): `reason`, `n_events`, `total_hours` "
  "(1 decimal), `avg_minutes` (1 decimal). Keep only reasons with more than 500 total hours. Longest total first.",
  """
SELECT reason,
       COUNT(*) AS n_events,
       ROUND(SUM((julianday(end_time) - julianday(start_time)) * 24), 1)      AS total_hours,
       ROUND(AVG((julianday(end_time) - julianday(start_time)) * 24 * 60), 1) AS avg_minutes
FROM downtime
WHERE end_time IS NOT NULL
GROUP BY reason
HAVING SUM((julianday(end_time) - julianday(start_time)) * 24) > 500
ORDER BY total_hours DESC;""",
  "Duration in SQLite: (julianday(end_time) - julianday(start_time)) gives days. Times 24 for hours.",
  "WHERE (row filter), GROUP BY, aggregates, HAVING (group filter), ORDER BY, all in one. "
  "Other databases spell the duration differently (DATEDIFF, or subtracting timestamps); the shape of the query is the same.")

# =============================================================================== LEVEL 3
D("3.01", "First join",
  "Orders placed from 2026-06-22 through 2026-06-28, with the customer's name: `order_id`, `customer_name`, "
  "`order_date`. Sort by `order_id`.",
  """
SELECT o.order_id, c.customer_name, o.order_date
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.order_date >= '2026-06-22'
  AND o.order_date <= '2026-06-28'
ORDER BY o.order_id;""",
  "FROM orders o JOIN customers c ON c.customer_id = o.customer_id. Short aliases keep it readable.",
  "A join matches each order row to the customer row with the same key. Each order has exactly one customer, "
  "so the row count stays the number of orders. Always know which side is 'one' and which is 'many'.")

D("3.02", "Three tables",
  "Cancelled orders of 10000 units or more: `order_id`, `customer_name`, `part_number`, `qty_ordered`. "
  "Sort by `order_id`.",
  """
SELECT o.order_id, c.customer_name, p.part_number, o.qty_ordered
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
JOIN products  p ON p.product_id  = o.product_id
WHERE o.status = 'Cancelled'
  AND o.qty_ordered >= 10000
ORDER BY o.order_id;""",
  "Add a second JOIN ... ON for products.",
  "Start FROM the table whose grain you want in the output (orders) and join the lookup tables onto it.")

D("3.03", "Join then aggregate",
  "Revenue by customer segment for non-cancelled orders: `segment`, `n_orders`, `revenue` "
  "(sum of `qty_ordered` x the order's `unit_price`, 0 decimals). Highest revenue first.",
  """
SELECT c.segment,
       COUNT(*) AS n_orders,
       ROUND(SUM(o.qty_ordered * o.unit_price), 0) AS revenue
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.status <> 'Cancelled'
GROUP BY c.segment
ORDER BY revenue DESC;""",
  "Join first so each order row carries its segment, then GROUP BY segment.",
  "Joining a 'many' table (orders) to its 'one' table (customers) is always safe to aggregate: no order is duplicated.")

D("3.04", "Keep rows without a match",
  "Every customer and how many orders they have placed. Customers with none must show 0. Return "
  "`customer_name`, `n_orders`; fewest orders first, then `customer_name`; first 10 rows.",
  """
SELECT c.customer_name, COUNT(o.order_id) AS n_orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id, c.customer_name
ORDER BY n_orders, c.customer_name
LIMIT 10;""",
  "LEFT JOIN keeps every customer. Then count a column from the orders side, not *.",
  "With a LEFT JOIN an unmatched customer still produces one row (with NULLs on the orders side). "
  "COUNT(*) would count that row as 1; COUNT(o.order_id) skips the NULL and gives 0.")

D("3.05", "Anti-join",
  "Products that have never been built (no lot exists for them): `part_number`, `launch_date`, "
  "sorted by `part_number`.",
  """
SELECT p.part_number, p.launch_date
FROM products p
LEFT JOIN lots l ON l.product_id = p.product_id
WHERE l.lot_id IS NULL
ORDER BY p.part_number;""",
  "LEFT JOIN, then keep only the rows where the right side came back empty.",
  "LEFT JOIN ... WHERE right.key IS NULL finds rows with no partner. NOT EXISTS does the same job. "
  "'What is missing?' questions (no orders, no scans, no test record) are all this pattern.")

D("3.06", "Filter in ON or in WHERE?",
  "For every FVI machine (`equipment.step_id` = 2): the number of lot steps it started in June 2026. "
  "Machines with none must appear with 0. Return `equip_name`, `n_steps`, sorted by `equip_name`.",
  """
SELECT e.equip_name, COUNT(ls.lot_step_id) AS n_steps
FROM equipment e
LEFT JOIN lot_steps ls
       ON ls.equip_id = e.equip_id
      AND ls.start_time >= '2026-06-01'
      AND ls.start_time <  '2026-07-01'
WHERE e.step_id = 2
GROUP BY e.equip_id, e.equip_name
ORDER BY e.equip_name;""",
  "If a machine is missing from your result, your date filter is in WHERE. Move it into the ON clause.",
  "A WHERE condition on the right-hand table throws away the NULL rows the LEFT JOIN just preserved, turning it "
  "into an inner join. Conditions on the optional table belong in ON; conditions on the kept table belong in WHERE.")

D("3.07", "Self-join",
  "FVI operators (`step_id` = 2) on shift C, each with their supervisor's name: `operator_name`, "
  "`supervisor_name`. Sort by `operator_name`.",
  """
SELECT o.full_name AS operator_name, s.full_name AS supervisor_name
FROM operators o
JOIN operators s ON s.operator_id = o.supervisor_id
WHERE o.role = 'Operator'
  AND o.shift = 'C'
  AND o.step_id = 2
ORDER BY operator_name;""",
  "Join `operators` to itself with two different aliases: one plays the operator, the other the supervisor.",
  "A table can be joined to itself whenever a row points at another row of the same table "
  "(employee to manager, part to parent assembly, step to previous step).")

D("3.08", "One-to-many",
  "Orders placed in April 2026 that were delivered in more than one shipment: `order_id`, `n_shipments`, "
  "`total_shipped`. Sort by `order_id`.",
  """
SELECT o.order_id,
       COUNT(*)           AS n_shipments,
       SUM(s.qty_shipped) AS total_shipped
FROM orders o
JOIN shipments s ON s.order_id = o.order_id
WHERE o.order_date >= '2026-04-01'
  AND o.order_date <  '2026-05-01'
GROUP BY o.order_id
HAVING COUNT(*) > 1
ORDER BY o.order_id;""",
  "After joining to shipments there is one row per shipment, so COUNT(*) per order is the number of shipments.",
  "Joining to a 'many' table repeats the 'one' side: an order with 3 shipments appears 3 times. That is exactly why "
  "SUM(o.qty_ordered) after this join would be wrong. Remember this; level 4 shows the fix.")

D("3.09", "Yield by family",
  "TEST yield by product family, using finished TEST rows (`step_id` = 1): `family`, `n_lots`, "
  "`yield_pct` (2 decimals). Worst yield first.",
  """
SELECT p.family,
       COUNT(*) AS n_lots,
       ROUND(100.0 * SUM(ls.qty_out) / SUM(ls.qty_in), 2) AS yield_pct
FROM lot_steps ls
JOIN lots l     ON l.lot_id = ls.lot_id
JOIN products p ON p.product_id = l.product_id
WHERE ls.step_id = 1
  AND ls.qty_out IS NOT NULL
GROUP BY p.family
ORDER BY yield_pct, p.family;""",
  "lot_steps does not know the family. Walk the keys: lot_steps -> lots -> products.",
  "Read the schema as a map: find the table with the measure, find the table with the label, and join along the "
  "keys between them. Every hop here is many-to-one, so nothing is duplicated.")

D("3.10", "Checkpoint: defect Pareto",
  "Visual-inspection rejects on BGA parts: `description` (from `defect_codes`) and `total_qty`, for defects "
  "recorded at the step named 'FVI' (filter on `steps.step_name`, not the id) on products in the BGA package. "
  "Biggest first (tie: `description`).",
  """
SELECT dc.description, SUM(d.qty) AS total_qty
FROM defects d
JOIN defect_codes dc ON dc.defect_code = d.defect_code
JOIN lot_steps ls    ON ls.lot_step_id = d.lot_step_id
JOIN steps s         ON s.step_id = ls.step_id
JOIN lots l          ON l.lot_id = ls.lot_id
JOIN products p      ON p.product_id = l.product_id
WHERE s.step_name = 'FVI'
  AND p.package = 'BGA'
GROUP BY dc.description
ORDER BY total_qty DESC, dc.description;""",
  "Start from defects (the grain you are summing) and join outward: defect_codes, lot_steps, steps, lots, products.",
  "Six tables, all many-to-one from the defects row, so the sum is safe. If you can write this without the "
  "schema panel, joins are no longer what slows you down.")

# =============================================================================== LEVEL 4
D("4.01", "Compare with an overall value",
  "Products priced above the average product price: `part_number`, `unit_price`. Most expensive first "
  "(tie: `part_number`).",
  """
SELECT part_number, unit_price
FROM products
WHERE unit_price > (SELECT AVG(unit_price) FROM products)
ORDER BY unit_price DESC, part_number;""",
  "A subquery in parentheses that returns one value can be used like a number.",
  "You cannot write WHERE unit_price > AVG(unit_price): aggregates are not available in WHERE. "
  "A scalar subquery computes the single value first.")

D("4.02", "Filter by a list from another query",
  "Customers that ordered at least one RF-family product in 2026 (any order status): `customer_name`, "
  "each once, A to Z.",
  """
SELECT c.customer_name
FROM customers c
WHERE c.customer_id IN (
        SELECT o.customer_id
        FROM orders o
        JOIN products p ON p.product_id = o.product_id
        WHERE p.family = 'RF'
          AND o.order_date >= '2026-01-01')
ORDER BY c.customer_name;""",
  "WHERE customer_id IN (SELECT customer_id FROM ...). Or use EXISTS.",
  "A join would repeat a customer once per matching order and force a DISTINCT. IN / EXISTS asks a yes-or-no "
  "question per customer, so each customer appears once by construction.")

D("4.03", "NOT EXISTS",
  "Customers who placed no order at all in Q2 2026 (April to June): `customer_name`, `since_date`, A to Z.",
  """
SELECT c.customer_name, c.since_date
FROM customers c
WHERE NOT EXISTS (
        SELECT 1
        FROM orders o
        WHERE o.customer_id = c.customer_id
          AND o.order_date >= '2026-04-01'
          AND o.order_date <  '2026-07-01')
ORDER BY c.customer_name;""",
  "NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id AND ...).",
  "The subquery refers to the outer row (c.customer_id): it is correlated. Prefer NOT EXISTS over NOT IN: "
  "if the NOT IN list contains a single NULL, NOT IN returns no rows at all.")

D("4.04", "Aggregate an aggregate",
  "How many lots does an order need? Looking only at orders that have at least one lot, return one row: "
  "`avg_lots_per_order` (2 decimals) and `max_lots_per_order`.",
  """
WITH per_order AS (
    SELECT order_id, COUNT(*) AS n_lots
    FROM lots
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT ROUND(AVG(n_lots), 2) AS avg_lots_per_order,
       MAX(n_lots)           AS max_lots_per_order
FROM per_order;""",
  "Two steps: first one row per order with its lot count, then average those counts.",
  "AVG(COUNT(*)) is not allowed. Whenever a question needs two levels of aggregation, build the first level in a "
  "CTE (WITH name AS (...)) and query it like a table.")

D("4.05", "Compare each row with its group",
  "Unusually large orders: non-cancelled orders whose value (`qty_ordered` x `unit_price`) is more than 4 times "
  "that customer's average non-cancelled order value. Return `order_id`, `customer_id`, `order_value`, "
  "`cust_avg_value` (both 2 decimals). Largest `order_value` first (tie: `order_id`).",
  """
WITH v AS (
    SELECT order_id, customer_id, qty_ordered * unit_price AS order_value
    FROM orders
    WHERE status <> 'Cancelled'
),
a AS (
    SELECT customer_id, AVG(order_value) AS cust_avg_value
    FROM v
    GROUP BY customer_id
)
SELECT v.order_id, v.customer_id,
       ROUND(v.order_value, 2)    AS order_value,
       ROUND(a.cust_avg_value, 2) AS cust_avg_value
FROM v
JOIN a ON a.customer_id = v.customer_id
WHERE v.order_value > 4 * a.cust_avg_value
ORDER BY v.order_value DESC, v.order_id;""",
  "CTE 1: one row per order with its value. CTE 2: one row per customer with the average. Join them.",
  "A chain of CTEs reads top to bottom like a recipe, and each step can be run and checked on its own. "
  "(Level 5 does the same thing in one pass with a window function.)")

D("4.06", "Aggregate before you join",
  "Fill rate by region for non-cancelled orders due on or before 2026-06-30: `region`, `total_ordered`, "
  "`total_shipped`, `fill_pct` (1 decimal). Sort by `region`. Careful: an order can have several shipments, "
  "or none.",
  """
WITH shipped AS (
    SELECT order_id, SUM(qty_shipped) AS qty_shipped
    FROM shipments
    GROUP BY order_id
)
SELECT c.region,
       SUM(o.qty_ordered)              AS total_ordered,
       SUM(COALESCE(s.qty_shipped, 0)) AS total_shipped,
       ROUND(100.0 * SUM(COALESCE(s.qty_shipped, 0)) / SUM(o.qty_ordered), 1) AS fill_pct
FROM orders o
JOIN customers c    ON c.customer_id = o.customer_id
LEFT JOIN shipped s ON s.order_id = o.order_id
WHERE o.status <> 'Cancelled'
  AND o.due_date <= '2026-06-30'
GROUP BY c.region
ORDER BY c.region;""",
  "If total_ordered looks too big, shipments multiplied your order rows. Sum shipments per order first, in a CTE.",
  "Join orders straight to shipments and an order with 3 shipments contributes its qty_ordered 3 times. "
  "Collapse the 'many' table to one row per key first, then join: the join becomes one-to-one and the sums are right.")

D("4.07", "Line yield",
  "Line yield by package for Completed lots: units leaving OQA (`step_id` 5 `qty_out`) divided by `start_qty`. "
  "Return `package`, `n_lots`, `line_yield_pct` (2 decimals). Worst first.",
  """
WITH final_out AS (
    SELECT lot_id, qty_out
    FROM lot_steps
    WHERE step_id = 5
      AND qty_out IS NOT NULL
)
SELECT p.package,
       COUNT(*) AS n_lots,
       ROUND(100.0 * SUM(f.qty_out) / SUM(l.start_qty), 2) AS line_yield_pct
FROM lots l
JOIN final_out f ON f.lot_id = l.lot_id
JOIN products p  ON p.product_id = l.product_id
WHERE l.status = 'Completed'
GROUP BY p.package
ORDER BY line_yield_pct, p.package;""",
  "A lot has up to five lot_steps rows. Reduce to the one row you need (step 5) before joining to lots.",
  "Filtering lot_steps down to one row per lot keeps the grain at 'one row per lot', so SUM(start_qty) is not inflated.")

D("4.08", "On-time delivery",
  "On-time delivery by region. An order is on time when its LAST shipment is on or before `due_date`. For orders "
  "with status 'Shipped': `region`, `n_orders`, `otd_pct` (1 decimal). Best region first.",
  """
WITH last_ship AS (
    SELECT order_id, MAX(ship_date) AS last_ship_date
    FROM shipments
    GROUP BY order_id
)
SELECT c.region,
       COUNT(*) AS n_orders,
       ROUND(100.0 * SUM(CASE WHEN ls.last_ship_date <= o.due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS otd_pct
FROM orders o
JOIN last_ship ls ON ls.order_id = o.order_id
JOIN customers c  ON c.customer_id = o.customer_id
WHERE o.status = 'Shipped'
GROUP BY c.region
ORDER BY otd_pct DESC, c.region;""",
  "CTE: last shipment date per order. Then a conditional aggregate for the on-time share.",
  "The whole craft is here: define the business rule precisely, reduce each table to the right grain, "
  "join one-to-one, then use conditional aggregation.")

D("4.09", "Stack results with UNION ALL",
  "Build a timeline for lot `LT-2603-0100`: one row for its creation (event 'CREATED' at `created_at`) and, for "
  "each of its steps, one row at the start (event like 'TEST start') and one at the end ('TEST end'). "
  "Return `event_time`, `event` in time order.",
  """
WITH l AS (
    SELECT lot_id, created_at FROM lots WHERE lot_number = 'LT-2603-0100'
)
SELECT created_at AS event_time, 'CREATED' AS event
FROM l
UNION ALL
SELECT ls.start_time, s.step_name || ' start'
FROM lot_steps ls
JOIN l       ON l.lot_id = ls.lot_id
JOIN steps s ON s.step_id = ls.step_id
UNION ALL
SELECT ls.end_time, s.step_name || ' end'
FROM lot_steps ls
JOIN l       ON l.lot_id = ls.lot_id
JOIN steps s ON s.step_id = ls.step_id
WHERE ls.end_time IS NOT NULL
ORDER BY event_time, event;""",
  "Three SELECTs with the same two columns, glued with UNION ALL. Text is concatenated with ||.",
  "UNION ALL stacks result sets; column count and order must match. Plain UNION also removes duplicates, which "
  "costs a sort and can hide real rows, so default to UNION ALL. Turning start/end columns into event rows is "
  "how you prepare data for timelines and WIP-over-time charts.")

D("4.10", "Checkpoint: find the sick tester",
  "For finished TEST rows (`step_id` 1) that started from 2026-03-01 up to but not including 2026-04-16, "
  "compare each tester's yield with the yield of all testers together. Return `equip_name`, `yield_pct`, "
  "`fleet_yield_pct`, `gap` (tester yield minus fleet yield; subtract first, then round), all 2 decimals. "
  "Only testers at least 1 point below the fleet. Worst first.",
  """
WITH t AS (
    SELECT equip_id, SUM(qty_in) AS qty_in, SUM(qty_out) AS qty_out
    FROM lot_steps
    WHERE step_id = 1
      AND qty_out IS NOT NULL
      AND start_time >= '2026-03-01'
      AND start_time <  '2026-04-16'
    GROUP BY equip_id
),
fleet AS (
    SELECT 100.0 * SUM(qty_out) / SUM(qty_in) AS fleet_yield FROM t
)
SELECT e.equip_name,
       ROUND(100.0 * t.qty_out / t.qty_in, 2)                     AS yield_pct,
       ROUND(fleet.fleet_yield, 2)                                AS fleet_yield_pct,
       ROUND(100.0 * t.qty_out / t.qty_in - fleet.fleet_yield, 2) AS gap
FROM t
JOIN equipment e ON e.equip_id = t.equip_id
CROSS JOIN fleet
WHERE 100.0 * t.qty_out / t.qty_in <= fleet.fleet_yield - 1
ORDER BY gap, e.equip_name;""",
  "CTE 1: in/out per tester. CTE 2: one row with the fleet yield. CROSS JOIN a one-row CTE to attach it to every row.",
  "A one-row CTE cross-joined onto the detail rows is the clean way to compare each group with the overall figure. "
  "This is how a real excursion gets found: a rate per machine against the fleet over a time window.")

# =============================================================================== LEVEL 5
D("5.01", "Top N per group",
  "The 2 most expensive products in each family: `family`, `part_number`, `unit_price`. Price ties go to the "
  "`part_number` that sorts first. Sort by `family`, then price high to low.",
  """
WITH r AS (
    SELECT family, part_number, unit_price,
           ROW_NUMBER() OVER (PARTITION BY family ORDER BY unit_price DESC, part_number) AS rn
    FROM products
)
SELECT family, part_number, unit_price
FROM r
WHERE rn <= 2
ORDER BY family, unit_price DESC, part_number;""",
  "ROW_NUMBER() OVER (PARTITION BY family ORDER BY unit_price DESC) numbers the rows inside each family. "
  "Filter on it in an outer query.",
  "A window function adds a column without collapsing rows. PARTITION BY restarts the numbering per group. "
  "It is computed after WHERE, so you cannot filter on it in the same SELECT: wrap it in a CTE.")

D("5.02", "Latest row per key",
  "Each customer's most recent order (latest `order_date`; if several that day, the highest `order_id`): "
  "`customer_id`, `order_id`, `order_date`, `status`. Sort by `customer_id`.",
  """
WITH r AS (
    SELECT customer_id, order_id, order_date, status,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date DESC, order_id DESC) AS rn
    FROM orders
)
SELECT customer_id, order_id, order_date, status
FROM r
WHERE rn = 1
ORDER BY customer_id;""",
  "Number each customer's orders newest first and keep number 1.",
  "GROUP BY customer_id with MAX(order_date) gives the date but not the rest of that row. "
  "ROW_NUMBER ... = 1 returns the whole row. 'Latest status / latest reading / latest price per X' is this pattern.")

D("5.03", "Rank inside groups",
  "Top 3 customers by revenue within each region (non-cancelled orders; revenue = sum of `qty_ordered` x "
  "`unit_price`): `region`, `customer_name`, `revenue` (0 decimals), `rnk`. Sort by `region`, `rnk`.",
  """
WITH rev AS (
    SELECT c.region, c.customer_name, SUM(o.qty_ordered * o.unit_price) AS revenue
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.status <> 'Cancelled'
    GROUP BY c.customer_id, c.region, c.customer_name
),
r AS (
    SELECT rev.*, RANK() OVER (PARTITION BY region ORDER BY revenue DESC) AS rnk
    FROM rev
)
SELECT region, customer_name, ROUND(revenue, 0) AS revenue, rnk
FROM r
WHERE rnk <= 3
ORDER BY region, rnk;""",
  "Aggregate to one row per customer first, then RANK() OVER (PARTITION BY region ORDER BY revenue DESC).",
  "Aggregate, then window, then filter: three CTE steps. On ties ROW_NUMBER gives 1,2,3; RANK gives 1,1,3; "
  "DENSE_RANK gives 1,1,2. Choose deliberately.")

D("5.04", "Share of total",
  "Share of all rejects by defect code: `defect_code`, `total_qty`, `pct_of_total` (1 decimal). "
  "Biggest first (tie: `defect_code`).",
  """
SELECT defect_code,
       SUM(qty) AS total_qty,
       ROUND(100.0 * SUM(qty) / SUM(SUM(qty)) OVER (), 1) AS pct_of_total
FROM defects
GROUP BY defect_code
ORDER BY total_qty DESC, defect_code;""",
  "An empty OVER () means 'across all rows of the result'. You can window over an aggregate: SUM(SUM(qty)) OVER ().",
  "Window functions run after GROUP BY, so SUM(SUM(qty)) OVER () totals the group sums. "
  "If that reads strangely, aggregate in a CTE first and then use SUM(total_qty) OVER ().")

D("5.05", "Running total (Pareto)",
  "Pareto of rejects: `defect_code`, `total_qty`, `cum_pct` = cumulative share of all rejects going from the "
  "biggest code down (1 decimal). Biggest first (tie: `defect_code`).",
  """
WITH t AS (
    SELECT defect_code, SUM(qty) AS total_qty
    FROM defects
    GROUP BY defect_code
)
SELECT defect_code, total_qty,
       ROUND(100.0 * SUM(total_qty) OVER (ORDER BY total_qty DESC, defect_code
                                          ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                   / SUM(total_qty) OVER (), 1) AS cum_pct
FROM t
ORDER BY total_qty DESC, defect_code;""",
  "SUM(x) OVER (ORDER BY ...) accumulates from the first row to the current one.",
  "With ORDER BY in the window the default frame is RANGE ... CURRENT ROW, which treats tied rows as one block and "
  "gives them the same running total. Writing ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW (or a unique sort key) "
  "makes it a true row-by-row running total.")

D("5.06", "Compare with the previous row",
  "Month-over-month shipped volume: `month` ('YYYY-MM' of `ship_date`), `qty` (units shipped), `prev_qty` "
  "(the previous month's qty), `pct_change` (1 decimal; NULL for the first month). Sort by `month`.",
  """
WITH m AS (
    SELECT strftime('%Y-%m', ship_date) AS month, SUM(qty_shipped) AS qty
    FROM shipments
    GROUP BY strftime('%Y-%m', ship_date)
)
SELECT month, qty,
       LAG(qty) OVER (ORDER BY month) AS prev_qty,
       ROUND(100.0 * (qty - LAG(qty) OVER (ORDER BY month)) / LAG(qty) OVER (ORDER BY month), 1) AS pct_change
FROM m
ORDER BY month;""",
  "LAG(qty) OVER (ORDER BY month) returns the qty of the row before this one.",
  "LAG looks back, LEAD looks forward. The first row has nothing before it, so LAG returns NULL and the arithmetic "
  "stays NULL. Month-over-month, week-over-week and 'change since last reading' are all LAG.")

D("5.07", "Queue time between steps",
  "Where do lots wait? The queue time of a step = its `start_time` minus the `end_time` of the same lot's "
  "previous step. Return `step_id`, `avg_queue_hours` (2 decimals) for steps 2 to 5. Sort by `step_id`.",
  """
WITH q AS (
    SELECT step_id,
           (julianday(start_time)
            - julianday(LAG(end_time) OVER (PARTITION BY lot_id ORDER BY step_id))) * 24 AS queue_hours
    FROM lot_steps
)
SELECT step_id, ROUND(AVG(queue_hours), 2) AS avg_queue_hours
FROM q
WHERE queue_hours IS NOT NULL
GROUP BY step_id
ORDER BY step_id;""",
  "LAG(end_time) OVER (PARTITION BY lot_id ORDER BY step_id) fetches the previous step of the same lot.",
  "PARTITION BY lot_id keeps LAG from reaching into another lot. Each lot's first step has no previous row, "
  "so its queue time is NULL and drops out. This one query locates the bottleneck of the line.")

D("5.08", "Moving average",
  "7-day moving average of lots created. First count lots per calendar day; `ma7` = the average of that day "
  "and the 6 days before it. Return `day`, `n_lots`, `ma7` (2 decimals) for June 2026 only. The value for "
  "1 June must still use the last days of May. Sort by `day`.",
  """
WITH d AS (
    SELECT DATE(created_at) AS day, COUNT(*) AS n_lots
    FROM lots
    GROUP BY DATE(created_at)
),
m AS (
    SELECT day, n_lots,
           AVG(n_lots) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW) AS ma7
    FROM d
)
SELECT day, n_lots, ROUND(ma7, 2) AS ma7
FROM m
WHERE day >= '2026-06-01'
  AND day <  '2026-07-01'
ORDER BY day;""",
  "Frame: ROWS BETWEEN 6 PRECEDING AND CURRENT ROW. Compute the window over all days, then filter to June in an outer query.",
  "WHERE runs before window functions. Filter to June first and 1 June has no earlier rows to average. "
  "Also note: a ROWS frame counts rows, not days, so it is only a 7-day average if every day has a row.")

D("5.09", "Compare each row with its partition",
  "Lots that tested badly for their product. Take finished TEST rows (`step_id` 1) that started in June 2026. "
  "Compare each row's yield % with the average yield % of the rows of the same product in that set. Return "
  "`lot_step_id`, `part_number`, `yield_pct`, `product_avg_pct` (2 decimals each) for rows 5 points or more "
  "below their product average. Sort by `lot_step_id`.",
  """
WITH y AS (
    SELECT ls.lot_step_id, p.part_number,
           100.0 * ls.qty_out / ls.qty_in AS yield_pct,
           AVG(100.0 * ls.qty_out / ls.qty_in) OVER (PARTITION BY p.product_id) AS product_avg_pct
    FROM lot_steps ls
    JOIN lots l     ON l.lot_id = ls.lot_id
    JOIN products p ON p.product_id = l.product_id
    WHERE ls.step_id = 1
      AND ls.qty_out IS NOT NULL
      AND ls.start_time >= '2026-06-01'
      AND ls.start_time <  '2026-07-01'
)
SELECT lot_step_id, part_number,
       ROUND(yield_pct, 2)        AS yield_pct,
       ROUND(product_avg_pct, 2)  AS product_avg_pct
FROM y
WHERE yield_pct <= product_avg_pct - 5
ORDER BY lot_step_id;""",
  "AVG(...) OVER (PARTITION BY product_id) puts the product's average next to every row.",
  "Drill 4.05 needed two CTEs and a join for 'row versus its group'. An aggregate with OVER (PARTITION BY ...) "
  "does it in one pass. Compare on the unrounded values; round only for display.")

D("5.10", "Checkpoint: top defects per family",
  "Top 3 TEST defect codes per product family, with each code's share of that family's TEST rejects "
  "(defects recorded on `step_id` 1 rows): `family`, `defect_code`, `qty`, `pct_of_family` (1 decimal), "
  "`rn` (1 to 3; ties by `defect_code`). Sort by `family`, `rn`.",
  """
WITH t AS (
    SELECT p.family, d.defect_code, SUM(d.qty) AS qty
    FROM defects d
    JOIN lot_steps ls ON ls.lot_step_id = d.lot_step_id
    JOIN lots l       ON l.lot_id = ls.lot_id
    JOIN products p   ON p.product_id = l.product_id
    WHERE ls.step_id = 1
    GROUP BY p.family, d.defect_code
),
r AS (
    SELECT t.*,
           ROW_NUMBER() OVER (PARTITION BY family ORDER BY qty DESC, defect_code) AS rn,
           100.0 * qty / SUM(qty) OVER (PARTITION BY family) AS pct_of_family
    FROM t
)
SELECT family, defect_code, qty, ROUND(pct_of_family, 1) AS pct_of_family, rn
FROM r
WHERE rn <= 3
ORDER BY family, rn;""",
  "Aggregate to family x code, then two window functions over PARTITION BY family: ROW_NUMBER and SUM.",
  "Join, aggregate, window, filter. Compute the share before filtering to the top 3, otherwise the "
  "denominator only contains the top 3.")

# =============================================================================== LEVEL 6
D("6.01", "Date parts",
  "Lots created per day of the week in 2026: `dow` (0 = Sunday ... 6 = Saturday) and `n_lots`. Sort by `dow`.",
  """
SELECT strftime('%w', created_at) AS dow, COUNT(*) AS n_lots
FROM lots
WHERE created_at >= '2026-01-01'
GROUP BY strftime('%w', created_at)
ORDER BY dow;""",
  "SQLite: strftime('%w', ts) is the weekday number, '%Y' the year, '%m' the month, '%H' the hour.",
  "Every database can pull parts out of a date; only the spelling differs (EXTRACT(DOW FROM ts) in Postgres, "
  "DATEPART(weekday, ts) in SQL Server, TO_CHAR(ts, 'D') in Oracle).")

D("6.02", "Durations",
  "Average processing time per step: `step_name`, `avg_hours` (`end_time` minus `start_time` of finished rows, "
  "2 decimals). Longest first.",
  """
SELECT s.step_name,
       ROUND(AVG((julianday(ls.end_time) - julianday(ls.start_time)) * 24), 2) AS avg_hours
FROM lot_steps ls
JOIN steps s ON s.step_id = ls.step_id
WHERE ls.end_time IS NOT NULL
GROUP BY s.step_name
ORDER BY avg_hours DESC;""",
  "julianday(x) turns a timestamp into a day number, so a difference is in days. Multiply by 24 for hours.",
  "Postgres and Oracle subtract timestamps directly; SQL Server, MySQL and Snowflake use DATEDIFF. "
  "Whatever the dialect, check the unit you get back before trusting the number.")

D("6.03", "Bucket by week",
  "Weekly TEST output in Q2 2026. Bucket finished TEST rows (`step_id` 1) by the Monday of the week of their "
  "`end_time`. Return `week_start`, `units_out` (sum of `qty_out`) for rows that ended from 2026-04-01 through "
  "2026-06-30. Sort by `week_start`.",
  """
SELECT DATE(end_time, 'weekday 0', '-6 days') AS week_start,
       SUM(qty_out) AS units_out
FROM lot_steps
WHERE step_id = 1
  AND end_time >= '2026-04-01'
  AND end_time <  '2026-07-01'
GROUP BY DATE(end_time, 'weekday 0', '-6 days')
ORDER BY week_start;""",
  "SQLite idiom for 'Monday of this week': DATE(ts, 'weekday 0', '-6 days') (jump to Sunday, go back 6 days).",
  "Truncating a timestamp to a bucket (day, week, month) and grouping by it is the basis of every trend chart. "
  "Postgres / Snowflake: DATE_TRUNC('week', ts). SQL Server: DATETRUNC(week, ts). Oracle: TRUNC(ts, 'IW').")

D("6.04", "Text that should be a number",
  "In `stg_fvi_scans` the `reject_qty` column is text and can be NULL, an empty string or 'N/A'. Return "
  "`scan_id`, `reject_qty` (raw) and `reject_clean` (an integer, 0 when the value is missing) for "
  "`scan_id` up to 40. Sort by `scan_id`.",
  """
SELECT scan_id, reject_qty,
       COALESCE(CAST(NULLIF(NULLIF(TRIM(reject_qty), ''), 'N/A') AS INTEGER), 0) AS reject_clean
FROM stg_fvi_scans
WHERE scan_id <= 40
ORDER BY scan_id;""",
  "NULLIF(x, 'N/A') turns 'N/A' into NULL. CAST(x AS INTEGER) converts. COALESCE(x, 0) replaces NULL with 0.",
  "Work from the inside out: TRIM, turn junk markers into NULL with NULLIF, CAST, then COALESCE a default. "
  "SQLite quietly casts 'N/A' to 0; most databases raise an error, so write it the careful way.")

D("6.05", "Standardize labels",
  "`station` in `stg_fvi_scans` has stray spaces, mixed case and '_' in place of '-'. Return `station_clean` "
  "(like 'FVI-03') and `n_scans`, sorted by `station_clean`.",
  """
SELECT REPLACE(UPPER(TRIM(station)), '_', '-') AS station_clean,
       COUNT(*) AS n_scans
FROM stg_fvi_scans
GROUP BY REPLACE(UPPER(TRIM(station)), '_', '-')
ORDER BY station_clean;""",
  "TRIM removes outer spaces, UPPER fixes case, REPLACE(text, '_', '-') swaps characters.",
  "Run SELECT DISTINCT on a label column before you ever group or join on it. "
  "'fvi-03', 'FVI_03' and ' FVI-03' are three different groups to the database.")

D("6.06", "Find duplicates",
  "Treat `lot_code` case-insensitively and ignore surrounding spaces (call it `lot_clean`). Which "
  "(`lot_clean`, `scanned_at`) pairs occur more than once in `stg_fvi_scans`? Return `lot_clean`, `scanned_at`, "
  "`n_copies`, sorted by `lot_clean`, `scanned_at`.",
  """
SELECT UPPER(TRIM(lot_code)) AS lot_clean, scanned_at, COUNT(*) AS n_copies
FROM stg_fvi_scans
GROUP BY UPPER(TRIM(lot_code)), scanned_at
HAVING COUNT(*) > 1
ORDER BY lot_clean, scanned_at;""",
  "GROUP BY the columns that should be unique, HAVING COUNT(*) > 1.",
  "This is the standard uniqueness check. Run it on the key of any table before joining to it: "
  "a key that is not unique multiplies your rows.")

D("6.07", "Deduplicate",
  "Keep one row per lot in `stg_fvi_scans`: the latest scan (highest `scanned_at`, then highest `scan_id`). "
  "Return `lot_clean`, `scanned_at`, `scan_id` for the first 25 lots A to Z.",
  """
WITH r AS (
    SELECT UPPER(TRIM(lot_code)) AS lot_clean, scanned_at, scan_id,
           ROW_NUMBER() OVER (PARTITION BY UPPER(TRIM(lot_code))
                              ORDER BY scanned_at DESC, scan_id DESC) AS rn
    FROM stg_fvi_scans
)
SELECT lot_clean, scanned_at, scan_id
FROM r
WHERE rn = 1
ORDER BY lot_clean
LIMIT 25;""",
  "ROW_NUMBER() partitioned by the cleaned key, newest first, keep rn = 1.",
  "The same 'latest row per key' pattern from level 5, now used for cleaning. DISTINCT only removes rows that are "
  "identical in every column; ROW_NUMBER lets you say which copy survives.")

D("6.08", "Slice and build text",
  "`lot_number` looks like 'LT-2603-0100' (yy, mm, sequence). Build `ym` as 'YYYY-MM' from the lot number "
  "itself (not from `created_at`) and count lots: `ym`, `n_lots`, for lot numbers of 2026 only. Sort by `ym`.",
  """
SELECT '20' || SUBSTR(lot_number, 4, 2) || '-' || SUBSTR(lot_number, 6, 2) AS ym,
       COUNT(*) AS n_lots
FROM lots
WHERE SUBSTR(lot_number, 4, 2) = '26'
GROUP BY '20' || SUBSTR(lot_number, 4, 2) || '-' || SUBSTR(lot_number, 6, 2)
ORDER BY ym;""",
  "SUBSTR(text, start, length) counts from 1. Join text with ||.",
  "Codes that pack several facts into one string are everywhere in manufacturing (lot numbers, date codes, part "
  "numbers). SUBSTR plus || unpacks them. SQL Server uses SUBSTRING and + (or CONCAT).")

D("6.09", "Reconcile two sources",
  "Which cleaned lot codes in `stg_fvi_scans` do not exist in `lots.lot_number`? Return `lot_clean`, "
  "each once, A to Z.",
  """
SELECT DISTINCT UPPER(TRIM(s.lot_code)) AS lot_clean
FROM stg_fvi_scans s
LEFT JOIN lots l ON l.lot_number = UPPER(TRIM(s.lot_code))
WHERE l.lot_id IS NULL
ORDER BY lot_clean;""",
  "An anti-join, but the join key has to be cleaned first.",
  "Clean the key inside the ON clause or the comparison fails on case and spaces and everything looks like an orphan. "
  "Reconciling a new data source against the master table is the first thing to do with any import.")

D("6.10", "Checkpoint: cycle time",
  "Cycle time by priority. For Completed lots created in May 2026, cycle time = the OQA (`step_id` 5) "
  "`end_time` minus `created_at`, in days. Return `priority`, `n_lots`, `avg_days`, `max_days` "
  "(2 decimals). Sort by `priority`.",
  """
SELECT l.priority,
       COUNT(*) AS n_lots,
       ROUND(AVG(julianday(ls.end_time) - julianday(l.created_at)), 2) AS avg_days,
       ROUND(MAX(julianday(ls.end_time) - julianday(l.created_at)), 2) AS max_days
FROM lots l
JOIN lot_steps ls ON ls.lot_id = l.lot_id
                 AND ls.step_id = 5
WHERE l.status = 'Completed'
  AND l.created_at >= '2026-05-01'
  AND l.created_at <  '2026-06-01'
GROUP BY l.priority
ORDER BY l.priority;""",
  "Join each lot to its single step-5 row, then subtract julianday values.",
  "A date range, a join that keeps one row per lot, a duration and an aggregate. "
  "This is the query behind every cycle-time KPI.")

# =============================================================================== LEVEL 7
D("7.01", "Pivot",
  "Yield by family as a pivot table: one row per `family`, with columns `test_yield`, `fvi_yield`, "
  "`tnr_yield` (% to 2 decimals, finished rows of steps 1, 2 and 3). Sort by `family`.",
  """
SELECT p.family,
       ROUND(100.0 * SUM(CASE WHEN ls.step_id = 1 THEN ls.qty_out END)
                   / SUM(CASE WHEN ls.step_id = 1 THEN ls.qty_in  END), 2) AS test_yield,
       ROUND(100.0 * SUM(CASE WHEN ls.step_id = 2 THEN ls.qty_out END)
                   / SUM(CASE WHEN ls.step_id = 2 THEN ls.qty_in  END), 2) AS fvi_yield,
       ROUND(100.0 * SUM(CASE WHEN ls.step_id = 3 THEN ls.qty_out END)
                   / SUM(CASE WHEN ls.step_id = 3 THEN ls.qty_in  END), 2) AS tnr_yield
FROM lot_steps ls
JOIN lots l     ON l.lot_id = ls.lot_id
JOIN products p ON p.product_id = l.product_id
WHERE ls.qty_out IS NOT NULL
GROUP BY p.family
ORDER BY p.family;""",
  "One SUM(CASE WHEN step_id = n THEN ... END) per output column.",
  "Rows to columns is conditional aggregation: group by what becomes the rows, write one CASE per column. "
  "It works in every database, unlike the vendor-specific PIVOT syntax.")

D("7.02", "First event per entity",
  "New customers per month. A customer is new in the month of their first order ever (any status). "
  "Return `month` ('YYYY-MM'), `new_customers`. Sort by `month`.",
  """
WITH first_order AS (
    SELECT customer_id, MIN(order_date) AS first_date
    FROM orders
    GROUP BY customer_id
)
SELECT strftime('%Y-%m', first_date) AS month, COUNT(*) AS new_customers
FROM first_order
GROUP BY strftime('%Y-%m', first_date)
ORDER BY month;""",
  "Step 1: each customer's first order date. Step 2: count customers per month of that date.",
  "'First event per entity, then group by when it happened' is the base of cohort analysis: "
  "first order, first failure, first pass, date of hire.")

D("7.03", "Present in every period",
  "Steady accounts: customers with at least one non-cancelled order in every one of the 12 months from "
  "2025-07 to 2026-06. Return `customer_name`, `n_orders` (their non-cancelled orders), A to Z.",
  """
SELECT c.customer_name, COUNT(*) AS n_orders
FROM orders o
JOIN customers c ON c.customer_id = o.customer_id
WHERE o.status <> 'Cancelled'
GROUP BY c.customer_id, c.customer_name
HAVING COUNT(DISTINCT strftime('%Y-%m', o.order_date)) = 12
ORDER BY c.customer_name;""",
  "Count the distinct months per customer and require 12.",
  "'Did X happen in all N periods / for all N items' is answered by HAVING COUNT(DISTINCT thing) = N. "
  "Same trick: lots that passed all five steps, operators certified on every station.")

D("7.04", "WIP snapshot",
  "Where is every WIP lot right now? Take the latest step row of each lot with status 'WIP' (highest "
  "`step_id`). If that row has no `end_time` the lot is in process at that step; otherwise it is waiting after "
  "it. Return `step_name`, `n_in_process`, `n_waiting`, in route order (`step_id`). "
  "(WIP lots with no step row yet are ignored.)",
  """
WITH last_step AS (
    SELECT ls.lot_id, ls.step_id, ls.end_time,
           ROW_NUMBER() OVER (PARTITION BY ls.lot_id ORDER BY ls.step_id DESC) AS rn
    FROM lot_steps ls
    JOIN lots l ON l.lot_id = ls.lot_id
    WHERE l.status = 'WIP'
)
SELECT s.step_name,
       SUM(CASE WHEN x.end_time IS NULL     THEN 1 ELSE 0 END) AS n_in_process,
       SUM(CASE WHEN x.end_time IS NOT NULL THEN 1 ELSE 0 END) AS n_waiting
FROM last_step x
JOIN steps s ON s.step_id = x.step_id
WHERE x.rn = 1
GROUP BY s.step_id, s.step_name
ORDER BY s.step_id;""",
  "Latest row per lot with ROW_NUMBER, then conditional aggregation by step.",
  "Two patterns you already own, combined. A 'current state' report is almost always: latest row per entity, "
  "then count by state.")

D("7.05", "Funnel",
  "Route funnel: how many lots reached each step, and what percentage of the lots that reached TEST is that? "
  "Return `step_name`, `lots_reached`, `pct_of_start` (1 decimal), in route order (`step_id`).",
  """
SELECT s.step_name,
       COUNT(DISTINCT ls.lot_id) AS lots_reached,
       ROUND(100.0 * COUNT(DISTINCT ls.lot_id)
             / (SELECT COUNT(DISTINCT lot_id) FROM lot_steps WHERE step_id = 1), 1) AS pct_of_start
FROM lot_steps ls
JOIN steps s ON s.step_id = ls.step_id
GROUP BY s.step_id, s.step_name
ORDER BY s.step_id;""",
  "Count distinct lots per step. Divide by the count at the first step (a scalar subquery works).",
  "A funnel is COUNT(DISTINCT entity) per stage divided by the count at the first stage. "
  "The drop between two stages tells you where units of work are lost or stuck.")

D("7.06", "Percentiles",
  "Cycle-time percentiles for Completed lots (`created_at` to the OQA `end_time`, in days) by priority: "
  "`priority`, `p50_days`, `p90_days` (2 decimals). Define pXX as the smallest cycle time whose CUME_DIST() "
  "within its priority is at least 0.XX. Sort by `priority`.",
  """
WITH ct AS (
    SELECT l.priority,
           julianday(ls.end_time) - julianday(l.created_at) AS days
    FROM lots l
    JOIN lot_steps ls ON ls.lot_id = l.lot_id AND ls.step_id = 5
    WHERE l.status = 'Completed'
),
r AS (
    SELECT priority, days,
           CUME_DIST() OVER (PARTITION BY priority ORDER BY days) AS cd
    FROM ct
)
SELECT priority,
       ROUND(MIN(CASE WHEN cd >= 0.5 THEN days END), 2) AS p50_days,
       ROUND(MIN(CASE WHEN cd >= 0.9 THEN days END), 2) AS p90_days
FROM r
GROUP BY priority
ORDER BY priority;""",
  "CUME_DIST() OVER (PARTITION BY priority ORDER BY days) is the fraction of rows at or below this one. "
  "Then MIN(CASE WHEN cd >= 0.9 THEN days END).",
  "Averages hide the tail, and the tail is what customers feel. Postgres, Oracle, Snowflake and SQL Server have "
  "PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY days); the CUME_DIST version works everywhere.")

D("7.07", "Running total per group",
  "Revenue in 2026 by region and month (non-cancelled orders, by `order_date`): `region`, `month` ('YYYY-MM'), "
  "`revenue` (0 decimals), `ytd_revenue` (running total within the region from January, 0 decimals). "
  "Sort by `region`, `month`.",
  """
WITH m AS (
    SELECT c.region,
           strftime('%Y-%m', o.order_date) AS month,
           SUM(o.qty_ordered * o.unit_price) AS revenue
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.status <> 'Cancelled'
      AND o.order_date >= '2026-01-01'
    GROUP BY c.region, strftime('%Y-%m', o.order_date)
)
SELECT region, month,
       ROUND(revenue, 0) AS revenue,
       ROUND(SUM(revenue) OVER (PARTITION BY region ORDER BY month), 0) AS ytd_revenue
FROM m
ORDER BY region, month;""",
  "SUM(revenue) OVER (PARTITION BY region ORDER BY month).",
  "PARTITION BY restarts the running total for each region. Accumulate the unrounded values and round last.")

D("7.08", "Overlapping intervals",
  "Which machines appear to keep processing through a breakdown? Count finished lot steps whose interval "
  "(`start_time` to `end_time`) overlaps a finished 'Breakdown' downtime on the same machine. Return "
  "`equip_name`, `n_steps` (distinct lot steps). Top 5 by `n_steps` (tie: `equip_name`).",
  """
SELECT e.equip_name, COUNT(DISTINCT ls.lot_step_id) AS n_steps
FROM lot_steps ls
JOIN downtime d  ON d.equip_id = ls.equip_id
                AND d.start_time < ls.end_time
                AND d.end_time   > ls.start_time
JOIN equipment e ON e.equip_id = ls.equip_id
WHERE d.reason = 'Breakdown'
GROUP BY e.equip_id, e.equip_name
ORDER BY n_steps DESC, e.equip_name
LIMIT 5;""",
  "Two intervals overlap when a.start < b.end AND a.end > b.start. Put that in the ON clause.",
  "Joins are not limited to '='. The overlap test is two inequalities and worth memorising: it answers "
  "'what was happening during X' for downtime, shifts, holds and promotions. COUNT(DISTINCT) because one step "
  "can overlap two breakdowns.")

D("7.09", "Gaps and islands",
  "Bad streaks at FVI. Compute the daily FVI yield (`step_id` 2, finished rows, by the date of `end_time`). "
  "Find every run of 3 or more consecutive calendar days with a daily yield below 98.0%. Return `run_start`, "
  "`run_end`, `n_days`, sorted by `run_start`.",
  """
WITH d AS (
    SELECT DATE(end_time) AS day,
           100.0 * SUM(qty_out) / SUM(qty_in) AS yield_pct
    FROM lot_steps
    WHERE step_id = 2
      AND qty_out IS NOT NULL
    GROUP BY DATE(end_time)
),
bad AS (
    SELECT day,
           julianday(day) - ROW_NUMBER() OVER (ORDER BY day) AS grp
    FROM d
    WHERE yield_pct < 98.0
)
SELECT MIN(day) AS run_start, MAX(day) AS run_end, COUNT(*) AS n_days
FROM bad
GROUP BY grp
HAVING COUNT(*) >= 3
ORDER BY run_start;""",
  "Keep only the bad days. For consecutive days, (day number minus row number) stays constant. Group by it.",
  "Inside a run of consecutive days both the date and the row number go up by 1, so their difference is the same "
  "for the whole run and changes at every gap. That difference is a ready-made group id. "
  "Streaks, sessions and continuous downtime are all found this way.")

D("7.10", "Checkpoint: ABC classification",
  "ABC classification of customers by revenue (non-cancelled orders, `qty_ordered` x `unit_price`). Order "
  "customers by revenue high to low (tie: `customer_name`) and compute the cumulative share of total revenue. "
  "Class 'A' while the cumulative share is at most 80, 'B' while at most 95, otherwise 'C' (classify on the "
  "unrounded share). Return `customer_name`, `revenue` (0 decimals), `cum_pct` (1 decimal), `abc`. "
  "Highest revenue first.",
  """
WITH rev AS (
    SELECT c.customer_name, SUM(o.qty_ordered * o.unit_price) AS revenue
    FROM orders o
    JOIN customers c ON c.customer_id = o.customer_id
    WHERE o.status <> 'Cancelled'
    GROUP BY c.customer_id, c.customer_name
),
cum AS (
    SELECT rev.*,
           100.0 * SUM(revenue) OVER (ORDER BY revenue DESC, customer_name
                                      ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
                 / SUM(revenue) OVER () AS cum_pct
    FROM rev
)
SELECT customer_name,
       ROUND(revenue, 0) AS revenue,
       ROUND(cum_pct, 1) AS cum_pct,
       CASE WHEN cum_pct <= 80 THEN 'A'
            WHEN cum_pct <= 95 THEN 'B'
            ELSE 'C' END AS abc
FROM cum
ORDER BY revenue DESC, customer_name;""",
  "Revenue per customer, running sum over total, then CASE on the cumulative share.",
  "Join, aggregate, running total, share of total and CASE in one pipeline. ABC / Pareto classification of "
  "customers, parts or defect codes is a classic industrial-engineering deliverable.")

# =============================================================================== LEVEL 8
D("8.01", "INSERT",
  "Add a new defect code to `defect_codes`: code 'V08', description 'Burr', category 'Visual'.",
  """
INSERT INTO defect_codes (defect_code, description, category)
VALUES ('V08', 'Burr', 'Visual');""",
  "INSERT INTO table (col1, col2, ...) VALUES (v1, v2, ...);",
  "Always name the columns. An INSERT without a column list breaks the day someone adds a column to the table.",
  kind="script",
  verify="SELECT defect_code, description, category FROM defect_codes WHERE defect_code >= 'V06' ORDER BY defect_code")

D("8.02", "UPDATE",
  "Engineering wants every Hot lot that is still WIP put on hold. Change the `status` of those lots to 'On Hold'.",
  """
UPDATE lots
SET status = 'On Hold'
WHERE status = 'WIP'
  AND priority = 'Hot';""",
  "UPDATE table SET col = value WHERE condition;",
  "An UPDATE without WHERE changes every row. Habit for life: write it as a SELECT with the same WHERE first, "
  "check the row count, then turn it into the UPDATE inside a transaction.",
  kind="script",
  verify="SELECT status, priority, COUNT(*) AS n_lots FROM lots GROUP BY status, priority ORDER BY status, priority")

D("8.03", "DELETE duplicates",
  "Delete the exact duplicate rows from `stg_fvi_scans`: rows that are identical in every column except "
  "`scan_id`. Keep the lowest `scan_id` of each group.",
  """
DELETE FROM stg_fvi_scans
WHERE scan_id NOT IN (
        SELECT MIN(scan_id)
        FROM stg_fvi_scans
        GROUP BY lot_code, station, inspector, scanned_at, reject_qty, remark);""",
  "Find the scan_id to keep per group (MIN), then delete everything not in that list.",
  "GROUP BY treats NULLs as equal, which is what you want here. scan_id is never NULL, so NOT IN is safe. "
  "In real work, SELECT the rows you are about to delete first.",
  kind="script",
  verify="SELECT COUNT(*) AS n_rows, SUM(scan_id) AS id_sum, MIN(scan_id) AS min_id, MAX(scan_id) AS max_id FROM stg_fvi_scans")

D("8.04", "UPDATE from another table",
  "Data fix: some orders are still 'Open' although their shipments add up to the full `qty_ordered`. "
  "Set the `status` of those orders to 'Shipped'.",
  """
UPDATE orders
SET status = 'Shipped'
WHERE status = 'Open'
  AND qty_ordered = (SELECT SUM(s.qty_shipped)
                     FROM shipments s
                     WHERE s.order_id = orders.order_id);""",
  "A correlated subquery in the WHERE of the UPDATE: (SELECT SUM(...) FROM shipments s WHERE s.order_id = orders.order_id).",
  "The subquery runs for each candidate order row. Orders with no shipments get NULL, and `qty_ordered = NULL` "
  "is not true, so they are left alone. Postgres / SQL Server also offer UPDATE ... FROM for this.",
  kind="script",
  verify="SELECT status, COUNT(*) AS n_orders FROM orders GROUP BY status ORDER BY status")

D("8.05", "CREATE TABLE and fill it",
  "Create a table `lot_yield` with columns `lot_id` INTEGER PRIMARY KEY, `final_qty` INTEGER NOT NULL, "
  "`yield_pct` REAL NOT NULL. Fill it with one row per Completed lot: `final_qty` = the OQA (`step_id` 5) "
  "`qty_out`, `yield_pct` = 100 x final_qty / start_qty (not rounded).",
  """
CREATE TABLE lot_yield (
    lot_id    INTEGER PRIMARY KEY,
    final_qty INTEGER NOT NULL,
    yield_pct REAL    NOT NULL
);

INSERT INTO lot_yield (lot_id, final_qty, yield_pct)
SELECT l.lot_id, ls.qty_out, 100.0 * ls.qty_out / l.start_qty
FROM lots l
JOIN lot_steps ls ON ls.lot_id = l.lot_id AND ls.step_id = 5
WHERE l.status = 'Completed';""",
  "CREATE TABLE name (col TYPE constraints, ...); then INSERT INTO name (cols) SELECT ...;",
  "PRIMARY KEY and NOT NULL are promises the database enforces for you: a duplicate lot_id or a missing yield "
  "fails loudly at load time instead of corrupting a report later. INSERT ... SELECT loads a table from a query.",
  kind="script",
  verify="SELECT COUNT(*) AS n_rows, SUM(final_qty) AS total_final, ROUND(AVG(yield_pct), 4) AS avg_yield, "
         "ROUND(MIN(yield_pct), 4) AS min_yield FROM lot_yield")

D("8.06", "CREATE VIEW",
  "Create a view `v_step_yield` with columns `step_name`, `total_in`, `total_out`, `yield_pct` (2 decimals), "
  "computed over finished `lot_steps` rows.",
  """
CREATE VIEW v_step_yield AS
SELECT s.step_name,
       SUM(ls.qty_in)  AS total_in,
       SUM(ls.qty_out) AS total_out,
       ROUND(100.0 * SUM(ls.qty_out) / SUM(ls.qty_in), 2) AS yield_pct
FROM lot_steps ls
JOIN steps s ON s.step_id = ls.step_id
WHERE ls.qty_out IS NOT NULL
GROUP BY s.step_name;""",
  "CREATE VIEW name AS SELECT ...;",
  "A view is a saved query: it stores no data and is always current. Use views to give a metric one agreed "
  "definition that every report reuses instead of ten slightly different copies.",
  kind="script",
  verify="SELECT step_name, total_in, total_out, yield_pct FROM v_step_yield ORDER BY step_name")

D("8.07", "Index a lookup",
  "This lookup reads all 20,000 rows of `lot_steps` to find five of them:\n\n"
  "`SELECT * FROM lot_steps WHERE lot_id = 2500;`\n\n"
  "Create an index so SQLite can SEARCH instead of SCAN. Put `EXPLAIN QUERY PLAN` in front of the query "
  "(in the Playground) to see the plan before and after.",
  """
CREATE INDEX idx_lot_steps_lot ON lot_steps (lot_id);""",
  "CREATE INDEX index_name ON table (column);",
  "Without an index the only way to find lot 2500 is to read every row (SCAN). An index is a sorted copy of the "
  "column with pointers back to the rows, so the engine can jump straight to the matches (SEARCH). "
  "Foreign-key columns you join or filter on are the first candidates.",
  kind="plan",
  plan_query="SELECT * FROM lot_steps WHERE lot_id = 2500",
  plan_regex=r"SEARCH lot_steps USING (COVERING )?INDEX \S+ \(lot_id=\?\)")

D("8.08", "Composite index",
  "Make this query seek on both conditions with ONE index:\n\n"
  "`SELECT lot_step_id, start_time FROM lot_steps WHERE equip_id = 7 AND start_time >= '2026-06-01';`",
  """
CREATE INDEX idx_lot_steps_equip_start ON lot_steps (equip_id, start_time);""",
  "An index can cover several columns. Order matters: equality column first, range column second.",
  "The index is sorted by equip_id, then by start_time within each machine, so the engine jumps to machine 7 "
  "and reads a contiguous slice of dates. Reversed (start_time, equip_id) it could only use the date range. "
  "Rule: equality columns first, then one range column.",
  kind="plan",
  plan_query="SELECT lot_step_id, start_time FROM lot_steps WHERE equip_id = 7 AND start_time >= '2026-06-01'",
  plan_regex=r"SEARCH lot_steps USING (COVERING )?INDEX \S+ \(equip_id=\? AND start_time>\?\)")
