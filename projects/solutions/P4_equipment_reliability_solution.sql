-- Project 4 reference solution. Try the project first; read this only to compare.
-- Finished events only (end_time IS NOT NULL) unless stated.

-- Q1. Breakdown league table: count, hours, MTTR (hours), MTBF (days between breakdown starts)
WITH b AS (
    SELECT equip_id, start_time, end_time,
           (julianday(end_time) - julianday(start_time)) * 24 AS hours,
           julianday(start_time) - julianday(LAG(start_time) OVER (PARTITION BY equip_id ORDER BY start_time)) AS days_since_prev
    FROM downtime
    WHERE reason = 'Breakdown' AND end_time IS NOT NULL
)
SELECT e.equip_name,
       COUNT(*) AS n_breakdowns,
       ROUND(SUM(b.hours), 1) AS breakdown_hours,
       ROUND(AVG(b.hours), 2) AS mttr_hours,
       ROUND(AVG(b.days_since_prev), 1) AS mtbf_days
FROM b
JOIN equipment e ON e.equip_id = b.equip_id
GROUP BY e.equip_id, e.equip_name
ORDER BY n_breakdowns DESC, e.equip_name
LIMIT 8;

-- Q2. Availability per machine over the whole year (365 days from 2025-07-01), planned vs unplanned
SELECT e.equip_name,
       ROUND(SUM(CASE WHEN d.category = 'Planned'   THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 ELSE 0 END), 0) AS planned_h,
       ROUND(SUM(CASE WHEN d.category = 'Unplanned' THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 ELSE 0 END), 0) AS unplanned_h,
       ROUND(100.0 * (1 - SUM((julianday(d.end_time) - julianday(d.start_time)) * 24) / (365 * 24.0)), 2) AS availability_pct
FROM equipment e
JOIN downtime d ON d.equip_id = e.equip_id
WHERE d.end_time IS NOT NULL
GROUP BY e.equip_id, e.equip_name
ORDER BY availability_pct
LIMIT 8;

-- Q3. Downtime hours pivot: one row per step, one column per reason
SELECT s.step_name,
       ROUND(SUM(CASE WHEN d.reason = 'PM'          THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 END), 0) AS pm_h,
       ROUND(SUM(CASE WHEN d.reason = 'Setup'       THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 END), 0) AS setup_h,
       ROUND(SUM(CASE WHEN d.reason = 'Breakdown'   THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 END), 0) AS breakdown_h,
       ROUND(SUM(CASE WHEN d.reason = 'No Material' THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 END), 0) AS no_material_h,
       ROUND(SUM(CASE WHEN d.reason = 'Engineering' THEN (julianday(d.end_time) - julianday(d.start_time)) * 24 END), 0) AS engineering_h
FROM downtime d
JOIN equipment e ON e.equip_id = d.equip_id
JOIN steps s     ON s.step_id = e.step_id
WHERE d.end_time IS NOT NULL
GROUP BY s.step_id, s.step_name
ORDER BY s.step_id;

-- Q4. Longest breakdown-free run per machine (days from the end of one breakdown to the start of the next)
WITH b AS (
    SELECT equip_id, start_time,
           julianday(start_time) - julianday(LAG(end_time) OVER (PARTITION BY equip_id ORDER BY start_time)) AS free_days
    FROM downtime
    WHERE reason = 'Breakdown' AND end_time IS NOT NULL
)
SELECT e.equip_name, ROUND(MAX(b.free_days), 1) AS longest_free_days
FROM b
JOIN equipment e ON e.equip_id = b.equip_id
GROUP BY e.equip_id, e.equip_name
ORDER BY longest_free_days
LIMIT 5;

-- Q5. Breakdowns by shift of the start time (A 07-15, B 15-23, C 23-07)
SELECT CASE WHEN CAST(strftime('%H', start_time) AS INTEGER) BETWEEN 7 AND 14  THEN 'A'
            WHEN CAST(strftime('%H', start_time) AS INTEGER) BETWEEN 15 AND 22 THEN 'B'
            ELSE 'C' END AS shift,
       COUNT(*) AS n_breakdowns,
       ROUND(AVG((julianday(end_time) - julianday(start_time)) * 24), 2) AS mttr_hours
FROM downtime
WHERE reason = 'Breakdown' AND end_time IS NOT NULL
GROUP BY shift
ORDER BY shift;

-- Q6. Capacity lost to unplanned downtime, in units, by step (hours x standard units per hour)
SELECT s.step_name,
       ROUND(SUM((julianday(d.end_time) - julianday(d.start_time)) * 24), 0) AS unplanned_hours,
       ROUND(SUM((julianday(d.end_time) - julianday(d.start_time)) * 24) * s.std_uph, 0) AS units_of_capacity_lost
FROM downtime d
JOIN equipment e ON e.equip_id = d.equip_id
JOIN steps s     ON s.step_id = e.step_id
WHERE d.category = 'Unplanned' AND d.end_time IS NOT NULL
GROUP BY s.step_id, s.step_name, s.std_uph
ORDER BY units_of_capacity_lost DESC;

-- Q7. What is down right now?
SELECT e.equip_name, d.reason, d.start_time,
       ROUND((julianday('2026-06-30 23:59:59') - julianday(d.start_time)) * 24, 1) AS hours_so_far
FROM downtime d
JOIN equipment e ON e.equip_id = d.equip_id
WHERE d.end_time IS NULL
ORDER BY d.start_time;
