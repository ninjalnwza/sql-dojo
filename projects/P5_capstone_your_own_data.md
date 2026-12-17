# Project 5: Capstone on your own data

**Start after Project 3 or 4.** This is the project that transfers the skill to your real work. Plan on a weekend, then keep extending it.

## Pick data you care about

Good candidates:

- Output of your own simulation model (entity log, station log, queue lengths per run). Comparing scenarios is a natural SQL job.
- A public dataset in an area you know.
- A non-confidential export from work, only if you are allowed to take it off the source system.

Do not copy confidential or personal company data into this folder. If in doubt, ask first or use simulated data. Aim for at least two related tables and a few thousand rows.

## Load it

```
"C:\Program Files\Python312\python.exe" tools\import_csv.py path\to\file1.csv path\to\file2.csv
```

Each CSV becomes a table in `data\mydata.db` (table name = file name). Restart nothing: pick `mydata.db` in the Playground's database list. Run the command again with `--replace` to reload a file.

## The work

1. **Profile every table** before analysing anything: row count, the grain ("one row per ___"), the key and whether it is unique, NULL counts in the columns you will use, min and max of dates and numbers, distinct values of labels.
2. **Clean what you found**: labels, text numbers, duplicates. Keep the cleaning in one CTE or view so every later query starts from the clean version.
3. **Write five questions a stakeholder would actually ask.** At least one must need a window function, one a join across tables, one a time trend.
4. **Answer them**, one commented query each. Reconcile every result against a simple total.
5. **Write one page**: what you found, how sure you are, what the data cannot tell.

## Rubric (score yourself, then fix the gaps)

| Area | Good looks like |
|---|---|
| Grain | Every CTE has a comment stating its grain. No accidental fan-out. |
| Correctness | Each headline number reconciles with an independent simple query. |
| Rules | Business definitions are written down once and used consistently. |
| Readability | CTE names say what they hold. One idea per CTE. No SELECT * in final queries. |
| NULLs | Every nullable column you filter or join on has a deliberate treatment. |
| Communication | The summary leads with the answer and has numbers, not adjectives. |

## Then move to your company's database

When you get read access to a real database (ask what engine it is: Oracle, SQL Server, Snowflake, PostgreSQL ...), redo two of these questions there. The query shapes stay the same; `cheatsheets/dialects.md` lists the spellings that change. Doing the same analysis in a second dialect is the fastest way to stop depending on any one of them.
