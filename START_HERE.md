# SQL Dojo: start here

A self-contained system for getting good at SQL fast: 78 auto-graded drills, 78 recall cards on a spaced schedule, 8 short lessons and 5 projects, all on one realistic manufacturing database. It runs locally in your browser and needs nothing installed beyond the Python you already have.

## Start

Double-click **`Start SQL Dojo.bat`**. A terminal window opens and your browser goes to `http://127.0.0.1:8765`. Keep the terminal open while you practise; close it (or press Ctrl+C in it) to stop.

Then press **Start today's session** and do what it gives you. That is the whole routine.

## The daily loop (30 to 45 minutes)

The Today page builds the session for you, in this order:

1. **Recall cards** (3 to 5 min). A question appears; answer out loud before revealing. Rate yourself honestly: Again, Hard, Good or Easy.
2. **Drill reviews** (up to 6). Drills you solved before, back just as they are about to fade. Write the query again from an empty editor.
3. **New drills** (4 per day). When a new level starts, its 5-minute lesson comes first.

Stop when the session ends. Doing a little every day beats a long session twice a week, because the spacing between attempts is what builds long-term memory.

On weekends, or once a level is finished, work on a **project** instead of adding more drills.

## How each principle is built in

| Principle | Where it lives |
|---|---|
| **Deliberate practice** | Every drill isolates one skill at the edge of what you can do, and the grader tells you immediately what is wrong: row count, which column, wrong order, fan-out. Each level ends with a checkpoint drill that combines everything. |
| **Active recall** | You type every query from an empty editor. The expected output is shown, the query never is. Cards make you produce the answer before you see it. |
| **Spaced repetition** | Each drill and card has its own schedule. A clean solve returns in 3 days, then about 8, 20 and 50. A hint brings it back sooner; showing the solution brings it back tomorrow. Reviews mix all levels, which is harder and works better than practising one topic in a block. |
| **Real projects** | Five open-ended briefs written the way requests arrive at work: vague, with a stakeholder, needing a definition, a conclusion and a number. The last one is on your own data. |

## What gives the biggest practical advantage

The content is ordered by how much real work each skill unlocks, not by textbook chapter.

1. **Filtering correctly**, including NULLs and date ranges (Level 1).
2. **GROUP BY with conditional aggregation** (Level 2). One query replaces a pivot table and three filtered exports.
3. **Joins without wrong totals** (Levels 3 and 4). Knowing the grain of each table and aggregating before joining is what makes your numbers trustworthy. Most people who "know SQL" still get this wrong.
4. **CTEs** (Level 4). Breaking a hard question into checkable steps.
5. **Window functions** (Level 5). Latest row per key, top N per group, previous-row comparisons, running totals. These six patterns answer most questions people call "advanced".
6. **Cleaning and dates** (Level 6). Real data is messy; this is where time actually goes.
7. **Recognising analysis shapes** (Level 7): pivot, cohort, funnel, percentiles, interval overlap, streaks, Pareto.
8. **Changing data and reading query plans** (Level 8). Short, because analysts mostly read.

Deliberately left out: database administration, stored procedures, triggers, vendor-specific features, recursive queries and exotic syntax. They cost a lot of time and are rarely what stands between you and an answer. Learn them when a job needs them.

## A six-week plan

| Week | Daily sessions | Weekend |
|---|---|---|
| 1 | Levels 1 and 2. If Level 1 is easy, solve its last two drills and press Skip. | Reread `cheatsheets/patterns.md` once. |
| 2 | Levels 3 and 4. This is the important fortnight; do not rush it. | Project 1: the yield excursion. |
| 3 | Level 5. | Project 2: delivery scorecard. |
| 4 | Levels 6 and 7. | Project 3: cycle time and the bottleneck. |
| 5 | Level 8, reviews. | Project 4: equipment reliability. |
| 6 | Reviews only, about 20 minutes. | Project 5: capstone on your own data. |

At the default settings every drill has been introduced by about day 23, and a session runs 20 to 45 minutes until then. Reviews stay near 20 minutes a day through week 8, then drop to a few minutes as the intervals stretch past a month. Keep the skill alive after that by answering one real question a week in SQL.

You can change the daily load at the bottom of the Today page. If sessions run over 45 minutes, lower "new drills per day" before you lower reviews.

## Rules that make it work

1. **Type, never paste.** Typing is retrieval; pasting is recognition.
2. **Attempt before any help.** Run a wrong query before you take the hint. A failed attempt followed by feedback teaches more than reading a correct answer.
3. **Two-minute rule.** Stuck for two minutes with no idea what to try: take the hint. Stuck after the hint: show the solution, read it, clear the editor, retype it from memory. It returns tomorrow.
4. **Say the grain first.** Before each query, say "one row per ___". This single habit prevents most wrong results.
5. **Read the reference solution after you pass.** Yours may be correct and clumsy. Notice one thing the reference does more simply.
6. **Rate honestly.** "Easy" pushes a drill far into the future. If you hesitated, it was not easy.
7. **Close the Schema panel when you can.** Knowing the tables from memory is part of fluency.

## What is in this folder

| Path | What it is |
|---|---|
| `Start SQL Dojo.bat` | Launches the app. |
| `lessons/` | The eight lessons (also shown in the app). |
| `projects/` | Project briefs. Reference solutions are in `projects/solutions/`; your work goes in `projects/my_work/`. |
| `cheatsheets/patterns.md` | The twenty patterns on one page. |
| `cheatsheets/dialects.md` | What changes on Oracle, SQL Server, PostgreSQL and Snowflake. |
| `data/practice.db` | The practice database (SQLite). |
| `data/progress.json` | Your schedule and history. Created on first use. Back it up if you care about your streak. |
| `tools/import_csv.py` | Loads your own CSV files into `data/mydata.db` for the Playground. |
| `app/` | The program. `content_drills.py` and `content_cards.py` hold the drills and cards if you want to add your own. |

## The practice database

A made-up semiconductor back-end line: lots move through TEST, FVI, tape and reel, PACK and OQA. Thirteen tables: products, customers, orders, shipments, lots, lot_steps, steps, equipment, operators, defects, defect_codes, downtime, and a deliberately messy scanner export called stg_fvi_scans. About 78,000 rows.

All of it is synthetic: the companies, people, part numbers and yields are invented and no real company data is included. The dataset's "today" is frozen at **2026-06-30** so every drill has one stable answer; do not use the current date in queries.

It contains things to find: a tester that went bad for six weeks, a queue that grows over the year, customers who are always late, duplicated scans, orders with the wrong status.

## Good to know

- **Dialect.** The app uses SQLite. Levels 1 to 7 are standard SQL apart from date functions, which every database spells differently. See `cheatsheets/dialects.md` when you move to a company database.
- **Safety.** Every run uses a throwaway in-memory copy of the database. DROP, DELETE and UPDATE cannot damage anything. The server only answers requests from this computer.
- **Grading.** Your result set is compared with the reference result: values and column order always, row order when the drill asks for a sort, column names never. Any query that returns the right rows passes.
- **Starting over.** Close the app and delete `data/progress.json`.
- **Rebuilding the data.** `python app/build_db.py` regenerates `practice.db`. The project checkpoint numbers assume the shipped file.
- **Checking the content.** `python app/selfcheck.py` runs every reference solution through the grader.
- **If the browser does not open**, go to `http://127.0.0.1:8765` yourself. If that port is busy the terminal window shows the one it picked.
