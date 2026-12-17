"""Recall cards. Short questions with one clear answer; reviewed on a spaced schedule.
A card unlocks once you have solved a drill in its level (or skipped the level)."""

CARDS = []


def C(id, level, q, a):
    CARDS.append(dict(id=id, level=level, q=q.strip(), a=a.strip()))


# ------------------------------------------------------------------ Level 1
C("c101", 1, "In what order does the database logically process the clauses of a SELECT?",
  "FROM / JOIN -> WHERE -> GROUP BY -> HAVING -> SELECT (window functions here) -> DISTINCT -> ORDER BY -> LIMIT.\n"
  "This order explains most 'why is this not allowed' errors.")
C("c102", 1, "Why can't standard SQL use a SELECT alias inside WHERE, but can inside ORDER BY?",
  "WHERE runs before SELECT, so the alias does not exist yet. ORDER BY runs after SELECT.\n"
  "(SQLite and MySQL sometimes let it slide; do not rely on it.)")
C("c103", 1, "What does `WHERE col = NULL` return? What should you write?",
  "No rows. Any comparison with NULL is unknown, never true.\nWrite `col IS NULL` or `col IS NOT NULL`.")
C("c104", 1, "`WHERE status <> 'Completed'`: are rows where status is NULL returned?",
  "No. NULL <> 'Completed' is unknown, so the row is dropped.\n"
  "To keep them: `WHERE status <> 'Completed' OR status IS NULL`.")
C("c105", 1, "Why prefer `d >= '2026-03-01' AND d < '2026-04-01'` over `BETWEEN '2026-03-01' AND '2026-03-31'`?",
  "BETWEEN includes both ends, but '2026-03-31' means midnight, so a timestamp like 2026-03-31 14:00 is excluded.\n"
  "The half-open range is correct for dates and timestamps and needs no month-length arithmetic.")
C("c106", 1, "`WHERE a = 1 AND b = 2 OR c = 3`: how is it grouped?",
  "As `(a = 1 AND b = 2) OR c = 3`. AND binds tighter than OR.\nUse parentheses, or IN (...), whenever you mix them.")
C("c107", 1, "What do % and _ mean in LIKE?",
  "% matches any number of characters (including none). _ matches exactly one character.\n"
  "'LT-25%' = starts with LT-25. '%-0001' = ends with -0001.")
C("c108", 1, "`SELECT DISTINCT a, b`: what is made unique?",
  "The combination (a, b), i.e. the whole output row. DISTINCT is not a function you apply to one column.")
C("c109", 1, "A query has no ORDER BY. What order do the rows come back in?",
  "No guaranteed order. It may look stable and then change with data volume, an index or a version upgrade.\n"
  "If order matters, write ORDER BY, with a tie-breaker.")
C("c110", 1, "CASE WHEN: what happens when several branches match, and when none match and there is no ELSE?",
  "The first matching branch wins (top to bottom). No match and no ELSE gives NULL.")
C("c111", 1, "What does `SELECT 7 / 2` return in SQLite, Postgres and SQL Server, and how do you get 3.5?",
  "3. Integer divided by integer is integer division.\n"
  "Make one side a decimal: `7 * 1.0 / 2`, `7 / 2.0`, or CAST(7 AS REAL) / 2.")

# ------------------------------------------------------------------ Level 2
C("c201", 2, "COUNT(*) vs COUNT(col) vs COUNT(DISTINCT col)?",
  "COUNT(*) = number of rows.\nCOUNT(col) = rows where col is not NULL.\nCOUNT(DISTINCT col) = number of different non-NULL values.")
C("c202", 2, "WHERE vs HAVING?",
  "WHERE filters rows before grouping (cannot use aggregates).\n"
  "HAVING filters groups after aggregation (conditions on COUNT, SUM, AVG ...).")
C("c203", 2, "With GROUP BY, what is every column in SELECT required to be?",
  "Either listed in GROUP BY or wrapped in an aggregate function.\n"
  "Say the grain first: 'one row per ___'. That blank is your GROUP BY.")
C("c204", 2, "Predict: column x holds 10, NULL, 20. What are COUNT(*), COUNT(x), SUM(x), AVG(x)?",
  "3, 2, 30, 15.\nAggregates skip NULLs, so AVG divides by 2, not 3.")
C("c205", 2, "Write the pattern that counts only the rows meeting a condition, inside a GROUP BY query.",
  "SUM(CASE WHEN condition THEN 1 ELSE 0 END)\n"
  "As a rate: 100.0 * SUM(CASE WHEN condition THEN 1 ELSE 0 END) / COUNT(*)")
C("c206", 2, "Lot A: 500 in, 450 out. Lot B: 5000 in, 4950 out. Average of the yields vs overall yield?",
  "Average of yields = (90% + 99%) / 2 = 94.5%.\nOverall = 5400 / 5500 = 98.2%.\n"
  "For rates use SUM(numerator) / SUM(denominator). Never average percentages.")
C("c207", 2, "What does SUM(x) return when no rows match? And COUNT(*)?",
  "SUM returns NULL (not 0). COUNT(*) returns 0.\nUse COALESCE(SUM(x), 0) when you need a zero.")
C("c208", 2, "You want only March rows counted, and only groups with more than 5 rows shown. Where does each condition go?",
  "March -> WHERE (it changes what is counted).\nMore than 5 -> HAVING COUNT(*) > 5 (it filters finished groups).")

# ------------------------------------------------------------------ Level 3
C("c301", 3, "INNER JOIN vs LEFT JOIN?",
  "INNER: only rows with a match on both sides.\n"
  "LEFT: every row of the left table; where there is no match the right-side columns are NULL.")
C("c302", 3, "Why does a filter on the right table in WHERE break a LEFT JOIN? Where should it go?",
  "Unmatched rows have NULL in the right table's columns, so the WHERE test fails and they are removed: "
  "the LEFT JOIN behaves like an INNER JOIN.\nPut the condition in the ON clause.")
C("c303", 3, "Write the anti-join: customers with no orders.",
  "SELECT c.* FROM customers c\nLEFT JOIN orders o ON o.customer_id = c.customer_id\nWHERE o.order_id IS NULL;\n\n"
  "or: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)")
C("c304", 3, "What is join fan-out and what does it do to SUM?",
  "Joining a 'one' row to several 'many' rows repeats the 'one' row. Any SUM or COUNT of the 'one' side is "
  "then inflated.\nFix: aggregate the 'many' table to one row per key first, then join.")
C("c305", 3, "With a LEFT JOIN, why use COUNT(o.order_id) and not COUNT(*) to count matches?",
  "A customer with no orders still yields one row (all NULLs on the order side). COUNT(*) counts it as 1; "
  "COUNT(o.order_id) skips the NULL and gives 0.")
C("c306", 3, "How do you check that a join did not duplicate or drop rows?",
  "Compare the row count before and after the join, and check that the join key is unique on the 'one' side:\n"
  "SELECT key, COUNT(*) FROM t GROUP BY key HAVING COUNT(*) > 1;")
C("c307", 3, "When do you join a table to itself?",
  "When a row refers to another row of the same table: operator -> supervisor, part -> parent, "
  "step -> previous step. Use two aliases and treat them as two tables.")
C("c308", 3, "What does CROSS JOIN produce, and what is it good for?",
  "Every combination of the two tables (n x m rows).\n"
  "Uses: building a complete grid (every machine x every day) so missing combinations show as 0; "
  "attaching a one-row result to every row.")
C("c309", 3, "You need a measure from table A labelled by a column in table D. How do you find the join path?",
  "Follow the keys on the schema: A -> B -> C -> D, each hop on its foreign key.\n"
  "Start FROM the table whose grain you are measuring and check each hop is many-to-one.")

# ------------------------------------------------------------------ Level 4
C("c401", 4, "What is a CTE and why use one?",
  "WITH name AS (SELECT ...) defines a named result you can query like a table in the same statement.\n"
  "It turns a nested query into readable steps, each with a clear grain, that you can test one at a time.")
C("c402", 4, "Why is NOT IN (subquery) dangerous?",
  "If the subquery returns even one NULL, `x NOT IN (...)` is never true and you get zero rows.\n"
  "Use NOT EXISTS, which behaves correctly with NULLs.")
C("c403", 4, "What is a correlated subquery?",
  "A subquery that refers to a column of the outer query, so it is evaluated per outer row.\n"
  "Example: WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)")
C("c404", 4, "UNION vs UNION ALL?",
  "UNION ALL stacks the results and keeps everything.\nUNION also removes duplicate rows (extra sort, and it can hide real rows).\n"
  "Default to UNION ALL.")
C("c405", 4, "orders has several shipments and several lots. You need shipped qty and lot count per order. What goes wrong if you join all three, and what is the fix?",
  "Each shipment row pairs with each lot row (2 shipments x 3 lots = 6 rows), so both totals are inflated.\n"
  "Fix: one CTE per child table aggregated to one row per order, then join those to orders.")
C("c406", 4, "Why can't you write `WHERE price > AVG(price)`? What do you write instead?",
  "Aggregates are computed after WHERE.\nUse a scalar subquery: WHERE price > (SELECT AVG(price) FROM products)")
C("c407", 4, "IN (subquery) or JOIN: which one to check 'has at least one matching row'?",
  "IN / EXISTS. They answer yes or no per outer row, so outer rows are never duplicated.\n"
  "A JOIN returns one row per match and needs DISTINCT to undo it.")
C("c408", 4, "How do you compute an 'average of counts' such as average lots per order?",
  "Two levels: a CTE with COUNT(*) per order, then AVG over that CTE.\nAggregates cannot be nested directly.")

# ------------------------------------------------------------------ Level 5
C("c501", 5, "How does a window function differ from GROUP BY?",
  "GROUP BY collapses rows into one per group. A window function keeps every row and adds a value computed "
  "over a set of related rows.")
C("c502", 5, "Name the three parts inside OVER ( ... ).",
  "PARTITION BY (which rows belong together), ORDER BY (their sequence), and the frame "
  "(ROWS BETWEEN ... : how far the window reaches around the current row).")
C("c503", 5, "Values 10, 10, 8 ordered descending. What do ROW_NUMBER, RANK and DENSE_RANK give?",
  "ROW_NUMBER: 1, 2, 3 (ties broken arbitrarily unless you add a tie-breaker)\nRANK: 1, 1, 3\nDENSE_RANK: 1, 1, 2")
C("c504", 5, "Write the 'top 2 per group' pattern.",
  "WITH r AS (\n  SELECT t.*, ROW_NUMBER() OVER (PARTITION BY grp ORDER BY val DESC) AS rn\n  FROM t\n)\n"
  "SELECT * FROM r WHERE rn <= 2;")
C("c505", 5, "Why can't you put a window function in WHERE? What do you do?",
  "Window functions are computed in the SELECT step, after WHERE.\n"
  "Compute it in a CTE or subquery and filter in the outer query. (Snowflake / BigQuery also have QUALIFY.)")
C("c506", 5, "SUM(x) OVER (ORDER BY d): what is the default frame, and what surprise does it cause?",
  "RANGE BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW. Rows that tie on d are 'peers' and all get the same "
  "running total.\nUse ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW, or a unique ORDER BY.")
C("c507", 5, "What do LAG(x) and LEAD(x) return, and what on the first / last row?",
  "LAG: x from the previous row in the window order. LEAD: from the next row.\n"
  "On the first (LAG) or last (LEAD) row: NULL, unless you pass a default, LAG(x, 1, 0).")
C("c508", 5, "Write 'percent of total' without a subquery.",
  "100.0 * x / SUM(x) OVER ()\nWithin a group: 100.0 * x / SUM(x) OVER (PARTITION BY grp)")
C("c509", 5, "Write the frame for a 7-row moving average. When is it not a 7-day average?",
  "AVG(x) OVER (ORDER BY day ROWS BETWEEN 6 PRECEDING AND CURRENT ROW)\n"
  "It counts rows, not days: if some days have no row it reaches further back than 7 days.")
C("c510", 5, "You need the latest reading per machine, with all its columns. Pattern?",
  "ROW_NUMBER() OVER (PARTITION BY machine ORDER BY reading_time DESC) AS rn, then keep rn = 1.\n"
  "MAX(reading_time) with GROUP BY gives only the time, not the rest of the row.")
C("c511", 5, "You want a moving average for June only, including a correct value on 1 June. Where does the June filter go?",
  "In an outer query, after the window is computed. A WHERE in the same query runs first and removes the "
  "May rows the window needs.")
C("c512", 5, "How do you get the time since the previous event of the same machine?",
  "ts - LAG(ts) OVER (PARTITION BY machine ORDER BY ts)\n"
  "PARTITION BY stops LAG from reaching into another machine's rows.")

# ------------------------------------------------------------------ Level 6
C("c601", 6, "What does COALESCE(a, b, c) return?",
  "The first argument that is not NULL (NULL if all are). Typical use: COALESCE(qty, 0).")
C("c602", 6, "What does NULLIF(a, b) return? Give the classic use.",
  "NULL when a = b, otherwise a.\nDivide-by-zero guard: x / NULLIF(y, 0) gives NULL instead of an error.\n"
  "Also: NULLIF(TRIM(txt), '') turns empty strings into NULL.")
C("c603", 6, "Truncate a date to the month: SQLite, Postgres / Snowflake, SQL Server, Oracle?",
  "SQLite: strftime('%Y-%m', d)\nPostgres / Snowflake: DATE_TRUNC('month', d)\n"
  "SQL Server: DATETRUNC(month, d) or FORMAT(d, 'yyyy-MM')\nOracle: TRUNC(d, 'MM')")
C("c604", 6, "Hours between two timestamps: SQLite vs the others?",
  "SQLite: (julianday(b) - julianday(a)) * 24\nSQL Server / MySQL / Snowflake: DATEDIFF(hour, a, b)-style functions\n"
  "Postgres: EXTRACT(EPOCH FROM b - a) / 3600\nOracle: (b - a) * 24")
C("c605", 6, "Write the dedupe pattern that keeps the newest row per business key.",
  "WITH r AS (\n  SELECT t.*, ROW_NUMBER() OVER (PARTITION BY key ORDER BY updated_at DESC) AS rn\n  FROM t\n)\n"
  "SELECT * FROM r WHERE rn = 1;")
C("c606", 6, "How do you list the values of a key that appear more than once?",
  "SELECT key, COUNT(*) FROM t GROUP BY key HAVING COUNT(*) > 1;")
C("c607", 6, "As text, is '10' < '9'? Why does it matter?",
  "Yes: text compares character by character, and '1' < '9'.\n"
  "Numbers stored as text sort and compare wrongly. CAST to a number first.")
C("c608", 6, "Why is `WHERE strftime('%Y', order_date) = '2026'` worse than a date range?",
  "Wrapping the column in a function forces the function to run on every row and prevents an index on "
  "order_date from being used.\nWrite: order_date >= '2026-01-01' AND order_date < '2027-01-01'.")
C("c609", 6, "Before grouping or joining on a text label from a new source, what do you check and fix?",
  "SELECT DISTINCT the column. Look for case differences, leading / trailing spaces and variant spellings.\n"
  "Normalise with TRIM, UPPER and REPLACE, in the GROUP BY and in the join condition.")
C("c610", 6, "String concatenation operator: standard SQL vs SQL Server?",
  "Standard (SQLite, Postgres, Oracle): a || b\nSQL Server: a + b\nPortable: CONCAT(a, b)")

# ------------------------------------------------------------------ Level 7
C("c701", 7, "How do you pivot rows into columns in any SQL dialect?",
  "GROUP BY the row label and write one conditional aggregate per column:\n"
  "SUM(CASE WHEN step = 'TEST' THEN qty END) AS test_qty, ...")
C("c702", 7, "Explain the gaps-and-islands trick for consecutive days.",
  "Keep the qualifying rows, then compute (date as a day number) - ROW_NUMBER() OVER (ORDER BY date).\n"
  "Within a run of consecutive days this difference is constant, so GROUP BY it: each group is one streak.")
C("c703", 7, "What is the condition for two intervals [a_start, a_end) and [b_start, b_end) to overlap?",
  "a_start < b_end AND a_end > b_start")
C("c704", 7, "Cohort analysis in two steps?",
  "1. First event per entity: MIN(date) GROUP BY entity.\n"
  "2. Group entities by the period of that first event (and, for retention, by periods since).")
C("c705", 7, "How do you find entities present in ALL of N periods?",
  "GROUP BY entity HAVING COUNT(DISTINCT period) = N")
C("c706", 7, "How do you compute a 90th percentile?",
  "Where available: PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY x).\n"
  "Anywhere: CUME_DIST() OVER (ORDER BY x), then the smallest x with CUME_DIST >= 0.9.")
C("c707", 7, "What is the 'grain' of a table or CTE, and why state it before every join?",
  "What one row represents: 'one row per order', 'one row per lot and step'.\n"
  "If you know the grain on both sides you know whether the join is one-to-one, many-to-one or a fan-out.")
C("c708", 7, "How is a funnel computed?",
  "COUNT(DISTINCT entity) per stage, divided by the count at the first stage (or at the previous stage for "
  "step-to-step conversion).")
C("c709", 7, "ABC / Pareto classification in SQL: the steps?",
  "Aggregate value per item -> running sum ordered by value descending -> divide by the grand total "
  "(SUM(v) OVER ()) -> CASE on the cumulative share.")
C("c710", 7, "'Current state per entity' report (for example WIP by step): pattern?",
  "Latest row per entity with ROW_NUMBER ... = 1, then GROUP BY the state and count.")

# ------------------------------------------------------------------ Level 8
C("c801", 8, "What is the safe routine for an UPDATE or DELETE on real data?",
  "1. Write it as a SELECT with the same WHERE and check the rows and the count.\n"
  "2. BEGIN a transaction.\n3. Run the change, check the affected-row count.\n4. COMMIT, or ROLLBACK if it is wrong.")
C("c802", 8, "What does a transaction guarantee?",
  "All statements between BEGIN and COMMIT take effect together or not at all (ROLLBACK undoes them). "
  "Others never see a half-finished change.")
C("c803", 8, "What is an index, and what does it cost?",
  "A sorted structure (B-tree) on one or more columns with pointers to the rows, so the engine can seek "
  "instead of reading the whole table.\nCost: extra storage and slower INSERT / UPDATE / DELETE.")
C("c804", 8, "Composite index on (a, b). Which filters can use it?",
  "a = ?  -> yes\na = ? AND b > ?  -> yes, both\nb = ? alone -> no (leftmost-prefix rule)\n"
  "Order the columns: equality columns first, then the range column.")
C("c805", 8, "In a SQLite query plan, what do SCAN and SEARCH mean?",
  "SCAN = reads every row of the table (or index).\nSEARCH = uses an index (or the primary key) to jump to "
  "the matching rows.\nOther databases show the same idea as Seq Scan / Index Scan or Table Scan / Index Seek.")
C("c806", 8, "PRIMARY KEY vs FOREIGN KEY vs UNIQUE?",
  "PRIMARY KEY: identifies a row; unique and not NULL; one per table.\n"
  "FOREIGN KEY: a column that must match a key in another table.\nUNIQUE: no duplicates allowed, any number per table.")
C("c807", 8, "View vs table?",
  "A view is a stored query: no data of its own, always reflects the current tables.\n"
  "A table stores data. (A materialized view stores the result and must be refreshed.)")
C("c808", 8, "DELETE vs TRUNCATE vs DROP?",
  "DELETE removes the rows you select (WHERE), can be rolled back.\nTRUNCATE empties the whole table quickly.\n"
  "DROP removes the table itself.")
C("c809", 8, "Why avoid SELECT * in queries that other things depend on?",
  "It breaks or silently changes when columns are added or reordered, drags unneeded data, "
  "and hides which columns the query really uses.")
C("c810", 8, "Fact table vs dimension table?",
  "Fact: events or measurements, many rows, mostly keys and numbers (lot_steps, defects, shipments).\n"
  "Dimension: descriptive lookups, few rows (products, customers, equipment).\n"
  "Typical analysis: aggregate facts, grouped by dimension attributes.")
