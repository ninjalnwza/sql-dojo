-- Project 1 reference solution. Try the project first; read this only to compare.
-- Run one query at a time in the Playground.

-- Q1. Monthly TEST yield (by the month the TEST step started)
SELECT strftime('%Y-%m', start_time) AS month,
       COUNT(*) AS n_lots,
       ROUND(100.0 * SUM(qty_out) / SUM(qty_in), 2) AS yield_pct
FROM lot_steps
WHERE step_id = 1 AND qty_out IS NOT NULL
GROUP BY strftime('%Y-%m', start_time)
ORDER BY month;

-- Q2. Is it a product problem? Yield by family: March 2026 next to all other months
SELECT p.family,
       ROUND(100.0 * SUM(CASE WHEN ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-01' THEN ls.qty_out END)
                   / SUM(CASE WHEN ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-01' THEN ls.qty_in END), 2) AS march_yield,
       ROUND(100.0 * SUM(CASE WHEN NOT (ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-01') THEN ls.qty_out END)
                   / SUM(CASE WHEN NOT (ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-01') THEN ls.qty_in END), 2) AS other_months_yield
FROM lot_steps ls
JOIN lots l     ON l.lot_id = ls.lot_id
JOIN products p ON p.product_id = l.product_id
WHERE ls.step_id = 1 AND ls.qty_out IS NOT NULL
GROUP BY p.family
ORDER BY p.family;

-- Q3. Is it a machine problem? Yield by tester in March 2026
SELECT e.equip_name,
       COUNT(*) AS n_lots,
       ROUND(100.0 * SUM(ls.qty_out) / SUM(ls.qty_in), 2) AS yield_pct
FROM lot_steps ls
JOIN equipment e ON e.equip_id = ls.equip_id
WHERE ls.step_id = 1 AND ls.qty_out IS NOT NULL
  AND ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-01'
GROUP BY e.equip_name
ORDER BY yield_pct;

-- Q4. Bracket the excursion: weekly yield of TST-07 against the other testers, Feb to May 2026
SELECT DATE(ls.start_time, 'weekday 0', '-6 days') AS week_start,
       ROUND(100.0 * SUM(CASE WHEN e.equip_name = 'TST-07'  THEN ls.qty_out END)
                   / SUM(CASE WHEN e.equip_name = 'TST-07'  THEN ls.qty_in  END), 2) AS tst07_yield,
       ROUND(100.0 * SUM(CASE WHEN e.equip_name <> 'TST-07' THEN ls.qty_out END)
                   / SUM(CASE WHEN e.equip_name <> 'TST-07' THEN ls.qty_in  END), 2) AS others_yield
FROM lot_steps ls
JOIN equipment e ON e.equip_id = ls.equip_id
WHERE ls.step_id = 1 AND ls.qty_out IS NOT NULL
  AND ls.start_time >= '2026-02-01' AND ls.start_time < '2026-06-01'
GROUP BY DATE(ls.start_time, 'weekday 0', '-6 days')
ORDER BY week_start;

-- Q5. What failed? Defect mix on TST-07 vs the other testers inside the window
WITH d AS (
    SELECT CASE WHEN e.equip_name = 'TST-07' THEN 'TST-07' ELSE 'others' END AS grp,
           dc.defect_code, dc.description, SUM(df.qty) AS qty
    FROM defects df
    JOIN defect_codes dc ON dc.defect_code = df.defect_code
    JOIN lot_steps ls    ON ls.lot_step_id = df.lot_step_id
    JOIN equipment e     ON e.equip_id = ls.equip_id
    WHERE ls.step_id = 1
      AND ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-16'
    GROUP BY grp, dc.defect_code, dc.description
)
SELECT defect_code, description,
       ROUND(100.0 * SUM(CASE WHEN grp = 'TST-07' THEN qty END) / (SELECT SUM(qty) FROM d WHERE grp = 'TST-07'), 1) AS tst07_share_pct,
       ROUND(100.0 * SUM(CASE WHEN grp = 'others' THEN qty END) / (SELECT SUM(qty) FROM d WHERE grp = 'others'), 1) AS others_share_pct
FROM d
GROUP BY defect_code, description
ORDER BY defect_code;

-- Q6. Size the damage: units rejected on TST-07 beyond what the other testers' reject rate would predict
WITH w AS (
    SELECT CASE WHEN e.equip_name = 'TST-07' THEN 'TST-07' ELSE 'others' END AS grp,
           SUM(ls.qty_in) AS qty_in, SUM(ls.qty_in - ls.qty_out) AS rejects
    FROM lot_steps ls
    JOIN equipment e ON e.equip_id = ls.equip_id
    WHERE ls.step_id = 1 AND ls.qty_out IS NOT NULL
      AND ls.start_time >= '2026-03-01' AND ls.start_time < '2026-04-16'
    GROUP BY grp
)
SELECT t.qty_in  AS tst07_units_tested,
       t.rejects AS tst07_rejects,
       ROUND(100.0 * t.rejects / t.qty_in, 2) AS tst07_reject_pct,
       ROUND(100.0 * o.rejects / o.qty_in, 2) AS others_reject_pct,
       ROUND(t.rejects - 1.0 * t.qty_in * o.rejects / o.qty_in, 0) AS excess_rejects
FROM (SELECT * FROM w WHERE grp = 'TST-07') t
CROSS JOIN (SELECT * FROM w WHERE grp = 'others') o;
