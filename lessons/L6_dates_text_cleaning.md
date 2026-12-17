# Level 6: Dates, text and cleaning

**After this level** you can build time-series buckets and durations, and you can take a messy import and make it trustworthy. Real data is never as clean as the first five levels.

## Dates

The ideas are universal; the spelling changes per database. This database is SQLite:

| Need | SQLite |
|---|---|
| date part of a timestamp | `DATE(ts)` |
| month bucket | `strftime('%Y-%m', ts)` |
| Monday of the week | `DATE(ts, 'weekday 0', '-6 days')` |
| weekday number (0 = Sunday) | `strftime('%w', ts)` |
| days between | `julianday(b) - julianday(a)` |
| hours between | `(julianday(b) - julianday(a)) * 24` |
| shift a date | `DATE(d, '+7 days')`, `DATE(d, '-1 month')` |

Filter with half-open ranges on the bare column (`ts >= '2026-06-01' AND ts < '2026-07-01'`). Wrapping the column in a function inside WHERE is slower and stops indexes from being used.

## NULL tools

- `COALESCE(a, b, c)`: the first value that is not NULL. `COALESCE(qty, 0)`.
- `NULLIF(a, b)`: NULL when a equals b. `x / NULLIF(y, 0)` avoids divide-by-zero; `NULLIF(TRIM(txt), '')` turns empty strings into NULL.

## Text tools

`TRIM`, `UPPER` / `LOWER`, `REPLACE(text, from, to)`, `SUBSTR(text, start, length)`, `LENGTH`, `a || b` to concatenate, `CAST(x AS INTEGER)`.

## The cleaning routine

Do these in order on any new table before you trust it:

1. **Look at the labels.** `SELECT DISTINCT station FROM stg_fvi_scans;` Fix case, spaces and variants with `REPLACE(UPPER(TRIM(station)), '_', '-')`.
2. **Look at the numbers stored as text.** Turn junk markers into NULL, cast, then default: `COALESCE(CAST(NULLIF(NULLIF(TRIM(reject_qty), ''), 'N/A') AS INTEGER), 0)`.
3. **Check the key is unique.** `GROUP BY key HAVING COUNT(*) > 1`.
4. **Deduplicate with a rule.** `ROW_NUMBER() OVER (PARTITION BY key ORDER BY scanned_at DESC, scan_id DESC)`, keep 1.
5. **Reconcile against the master table.** Anti-join on the cleaned key: which codes do not exist in `lots`? Which lots are missing from the import?

The table `stg_fvi_scans` is a deliberately messy scanner export for exactly this practice.

## Trap

Text compares character by character: `'10' < '9'` is true. Cast before comparing or sorting numbers that arrived as text.
