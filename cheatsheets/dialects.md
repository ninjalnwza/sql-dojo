# Dialect differences

The Dojo runs on SQLite because it needs no installation. Everything in levels 1 to 7 is standard SQL except the items below. When you move to a company database, find out which engine it is and check this table; the query shapes do not change, only these spellings.

These are from memory of each product's documentation. Confirm against the manual of the version you actually use, especially for SQL Server and Oracle, where behaviour changed between versions.

| Need | SQLite (here) | PostgreSQL | SQL Server | Oracle | Snowflake |
|---|---|---|---|---|---|
| first n rows | `LIMIT 10` | `LIMIT 10` | `SELECT TOP 10 ...` | `FETCH FIRST 10 ROWS ONLY` | `LIMIT 10` |
| current date | `DATE('now')` | `CURRENT_DATE` | `CAST(GETDATE() AS date)` | `TRUNC(SYSDATE)` | `CURRENT_DATE` |
| truncate to month | `strftime('%Y-%m', d)` | `DATE_TRUNC('month', d)` | `DATETRUNC(month, d)` (2022+) | `TRUNC(d, 'MM')` | `DATE_TRUNC('month', d)` |
| truncate to week | `DATE(d, 'weekday 0', '-6 days')` | `DATE_TRUNC('week', d)` | `DATETRUNC(week, d)` (2022+) | `TRUNC(d, 'IW')` | `DATE_TRUNC('week', d)` |
| days between | `julianday(b) - julianday(a)` | `b::date - a::date` | `DATEDIFF(day, a, b)` | `b - a` | `DATEDIFF(day, a, b)` |
| hours between | `(julianday(b) - julianday(a)) * 24` | `EXTRACT(EPOCH FROM b - a) / 3600` | `DATEDIFF(minute, a, b) / 60.0` | `(b - a) * 24` | `DATEDIFF(minute, a, b) / 60.0` |
| add days | `DATE(d, '+7 days')` | `d + INTERVAL '7 days'` | `DATEADD(day, 7, d)` | `d + 7` | `DATEADD(day, 7, d)` |
| part of a date | `strftime('%m', d)` | `EXTRACT(MONTH FROM d)` | `DATEPART(month, d)` | `EXTRACT(MONTH FROM d)` | `EXTRACT(MONTH FROM d)` |
| concatenate | two pipe characters | two pipe characters | `+` or `CONCAT()` | two pipe characters | two pipe characters |
| substring | `SUBSTR(s, 1, 3)` | `SUBSTRING(s, 1, 3)` | `SUBSTRING(s, 1, 3)` | `SUBSTR(s, 1, 3)` | `SUBSTR(s, 1, 3)` |
| if NULL | `COALESCE(x, 0)` | `COALESCE(x, 0)` | `COALESCE(x, 0)` | `COALESCE(x, 0)` or `NVL` | `COALESCE(x, 0)` |
| percentile | `CUME_DIST()` pattern | `PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY x)` | `PERCENTILE_CONT` as a window function | `PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY x)` | `PERCENTILE_CONT(0.9) WITHIN GROUP (ORDER BY x)` |
| filter on a window function | wrap in a CTE | wrap in a CTE | wrap in a CTE | wrap in a CTE | `QUALIFY rn = 1` |
| query plan | `EXPLAIN QUERY PLAN` | `EXPLAIN ANALYZE` | Display Estimated Execution Plan | `EXPLAIN PLAN FOR` | Query Profile |

## Habits SQLite lets you get away with, and others do not

- **GROUP BY an alias or a column number** (`GROUP BY month`, `GROUP BY 1`). SQL Server and Oracle require the full expression. The reference solutions repeat the expression for that reason.
- **Selecting a column that is neither grouped nor aggregated.** SQLite returns an arbitrary value; most engines raise an error. Treat it as an error.
- **Loose types.** SQLite will store text in an integer column and cast 'N/A' to 0. Elsewhere a bad cast fails. Clean first, then cast.
- **Dates as text.** Here dates are ISO strings. Real databases have DATE and TIMESTAMP types; comparisons work the same, arithmetic uses the functions above.
- **Integer division** exists in SQLite, PostgreSQL and SQL Server (`7 / 2 = 3`). Oracle and MySQL return 3.5. Writing `100.0 *` is safe everywhere.
- **Double quotes.** Standard SQL uses single quotes for text and double quotes for identifiers. SQLite sometimes accepts double-quoted text; do not rely on it.
- **Case sensitivity of text comparison** differs per engine and per database setting. When it matters, normalise with `UPPER()` on both sides.
