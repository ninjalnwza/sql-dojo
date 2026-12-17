# Level 1: Retrieve and filter

**After this level** you can pull exactly the rows and columns you want out of one table, sorted, with derived columns. Every later level is this plus one more idea.

## The skeleton

```sql
SELECT   part_number, family, unit_price      -- which columns
FROM     products                             -- which table
WHERE    unit_price > 10                      -- which rows
ORDER BY unit_price DESC, part_number         -- in what order
LIMIT    10;                                  -- how many
```

You write it in this order, but the database processes it in a different one:

**FROM -> WHERE -> GROUP BY -> HAVING -> SELECT -> ORDER BY -> LIMIT**

Memorise that line. It explains most error messages you will ever get, for example why an alias made in SELECT cannot be used in WHERE (WHERE runs first) but can be used in ORDER BY.

## Filters you will use every day

| Need | Write |
|---|---|
| several allowed values | `region IN ('APAC', 'EMEA')` |
| a date range | `order_date >= '2026-03-01' AND order_date < '2026-04-01'` |
| starts with | `lot_number LIKE 'LT-2512-%'` |
| missing value | `order_id IS NULL` |
| not missing | `order_id IS NOT NULL` |
| if / else | `CASE WHEN unit_price < 2 THEN 'Low' ELSE 'High' END` |

## The three traps of this level

1. **NULL is not a value.** `x = NULL` and `x <> 5` are both "unknown" when x is NULL, and unknown rows are dropped. Use `IS NULL`, and decide what should happen to NULL rows whenever you write `<>` or `NOT IN`.
2. **AND binds tighter than OR.** `a AND b OR c` means `(a AND b) OR c`. Use parentheses or `IN`.
3. **No ORDER BY, no order.** If the order matters, write it, including a tie-breaker.

## Dates in this database

Dates are stored as text in ISO format (`2026-06-30`, `2026-06-30 14:05:00`), which sorts and compares correctly as text. Use half-open ranges (`>= start AND < next_start`). The dataset's "today" is 2026-06-30.

## How to practise

Open the Schema panel once, read the table names, then close it and try to work from memory. Type every query; do not paste. If you are stuck for more than two minutes, take the hint: struggling briefly helps memory, struggling long does not.
