# Level 8: Change, define, tune

**After this level** you can safely modify data, create your own tables and views, and make a slow query fast. Analysts read far more than they write, so this level is short, but mistakes here are the expensive kind.

## Changing data

```sql
INSERT INTO defect_codes (defect_code, description, category)
VALUES ('V08', 'Burr', 'Visual');

UPDATE lots
SET    status = 'On Hold'
WHERE  status = 'WIP' AND priority = 'Hot';

DELETE FROM stg_fvi_scans
WHERE  scan_id NOT IN (SELECT MIN(scan_id) FROM stg_fvi_scans GROUP BY lot_code, scanned_at);
```

**The safe routine, every time on real data:**

1. Write the change as a `SELECT` with the same `WHERE`. Look at the rows and the count.
2. `BEGIN;`
3. Run the change. Check the number of rows affected.
4. `COMMIT;` if it is right, `ROLLBACK;` if it is not.

An `UPDATE` or `DELETE` without `WHERE` changes every row. In the Dojo this is harmless (every run starts from a fresh copy); in production it is the classic disaster.

## Defining things

```sql
CREATE TABLE lot_yield (
    lot_id    INTEGER PRIMARY KEY,     -- unique, not NULL
    final_qty INTEGER NOT NULL,
    yield_pct REAL    NOT NULL
);

INSERT INTO lot_yield (lot_id, final_qty, yield_pct)
SELECT ... ;                           -- load from a query

CREATE VIEW v_step_yield AS
SELECT ... ;                           -- a saved query, always current
```

Constraints (`PRIMARY KEY`, `NOT NULL`, `UNIQUE`, `REFERENCES`) make the database reject bad data at load time instead of letting it poison a report later. Views give a metric one shared definition.

## Making queries fast

Put `EXPLAIN QUERY PLAN` in front of a query in the Playground:

- `SCAN lot_steps` reads every row.
- `SEARCH lot_steps USING INDEX ...` jumps straight to the matching rows.

```sql
CREATE INDEX idx_lot_steps_lot ON lot_steps (lot_id);
CREATE INDEX idx_lot_steps_equip_start ON lot_steps (equip_id, start_time);
```

Rules of thumb:

- Index the columns you filter and join on: foreign keys first.
- Composite index: equality columns first, then one range column. An index on `(a, b)` helps `a = ?` and `a = ? AND b > ?`, but not `b = ?` alone.
- Do not wrap an indexed column in a function in WHERE (`strftime('%Y', d) = '2026'`); use a range on the bare column.
- Filter early, select only the columns you need, and aggregate before joining.
- Indexes cost storage and slow down writes, so add them for queries that matter, not everywhere.

On most company databases you will not be allowed to create indexes yourself, but reading a plan and writing index-friendly filters is what gets your query to finish.
