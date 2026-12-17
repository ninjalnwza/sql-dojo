-- Project 3 reference solution. Try the project first; read this only to compare.

-- Q1. Monthly cycle time of Completed lots (created_at -> OQA end), by month created
WITH ct AS (
    SELECT strftime('%Y-%m', l.created_at) AS month,
           julianday(ls.end_time) - julianday(l.created_at) AS days
    FROM lots l
    JOIN lot_steps ls ON ls.lot_id = l.lot_id AND ls.step_id = 5
    WHERE l.status = 'Completed'
),
r AS (
    SELECT month, days, CUME_DIST() OVER (PARTITION BY month ORDER BY days) AS cd FROM ct
)
SELECT month, COUNT(*) AS n_lots,
       ROUND(AVG(days), 2) AS avg_days,
       ROUND(MIN(CASE WHEN cd >= 0.5 THEN days END), 2) AS p50_days,
       ROUND(MIN(CASE WHEN cd >= 0.9 THEN days END), 2) AS p90_days
FROM r
GROUP BY month
ORDER BY month;

-- Q2. Where does the time go? Queue vs process hours per step (Completed lots)
WITH s AS (
    SELECT ls.lot_id, ls.step_id,
           (julianday(ls.start_time)
            - julianday(COALESCE(LAG(ls.end_time) OVER (PARTITION BY ls.lot_id ORDER BY ls.step_id), l.created_at))) * 24 AS queue_h,
           (julianday(ls.end_time) - julianday(ls.start_time)) * 24 AS process_h
    FROM lot_steps ls
    JOIN lots l ON l.lot_id = ls.lot_id
    WHERE l.status = 'Completed'
)
SELECT st.step_name,
       ROUND(AVG(s.queue_h), 2)   AS avg_queue_h,
       ROUND(AVG(s.process_h), 2) AS avg_process_h,
       ROUND(100.0 * SUM(s.queue_h) / SUM(SUM(s.queue_h) + SUM(s.process_h)) OVER (), 1) AS queue_share_of_cycle_pct
FROM s
JOIN steps st ON st.step_id = s.step_id
GROUP BY st.step_id, st.step_name
ORDER BY st.step_id;

-- Q3. Is the FVI queue growing? Average wait before FVI by the month the lot arrived at FVI (TEST end)
WITH q AS (
    SELECT LAG(end_time) OVER (PARTITION BY lot_id ORDER BY step_id) AS arrived,
           step_id, start_time
    FROM lot_steps
)
SELECT strftime('%Y-%m', arrived) AS month,
       COUNT(*) AS n_lots,
       ROUND(AVG((julianday(start_time) - julianday(arrived)) * 24), 1) AS avg_fvi_queue_h
FROM q
WHERE step_id = 2
GROUP BY strftime('%Y-%m', arrived)
ORDER BY month;

-- Q4. Do Hot lots really jump the queue? Average queue hours per step by priority
WITH q AS (
    SELECT ls.step_id, l.priority,
           (julianday(ls.start_time)
            - julianday(LAG(ls.end_time) OVER (PARTITION BY ls.lot_id ORDER BY ls.step_id))) * 24 AS queue_h
    FROM lot_steps ls
    JOIN lots l ON l.lot_id = ls.lot_id
)
SELECT st.step_name,
       ROUND(AVG(CASE WHEN q.priority = 'Hot'    THEN q.queue_h END), 2) AS hot_queue_h,
       ROUND(AVG(CASE WHEN q.priority = 'Normal' THEN q.queue_h END), 2) AS normal_queue_h
FROM q
JOIN steps st ON st.step_id = q.step_id
WHERE q.queue_h IS NOT NULL
GROUP BY st.step_id, st.step_name
ORDER BY st.step_id;

-- Q5. FVI load: processing hours per month against the hours the 8 working FVI stations have
WITH m AS (
    SELECT strftime('%Y-%m', start_time) AS month,
           SUM((julianday(end_time) - julianday(start_time)) * 24) AS busy_h
    FROM lot_steps
    WHERE step_id = 2 AND end_time IS NOT NULL
    GROUP BY strftime('%Y-%m', start_time)
)
SELECT month,
       ROUND(busy_h, 0) AS busy_hours,
       8 * 24 * CAST(strftime('%d', DATE(month || '-01', '+1 month', '-1 day')) AS INTEGER) AS station_hours,
       ROUND(100.0 * busy_h / (8 * 24 * CAST(strftime('%d', DATE(month || '-01', '+1 month', '-1 day')) AS INTEGER)), 1) AS utilisation_pct
FROM m
ORDER BY month;

-- Q6. Lots waiting in front of FVI at the end of each day in June 2026
--     (+1 when TEST ends for a lot that goes on to FVI or is still WIP, -1 when FVI starts; running sum)
WITH ev AS (
    SELECT t.end_time AS ts, 1 AS delta
    FROM lot_steps t
    JOIN lots l ON l.lot_id = t.lot_id
    LEFT JOIN lot_steps f ON f.lot_id = t.lot_id AND f.step_id = 2
    WHERE t.step_id = 1 AND t.end_time IS NOT NULL
      AND (l.status = 'WIP' OR f.lot_step_id IS NOT NULL)
    UNION ALL
    SELECT start_time, -1 FROM lot_steps WHERE step_id = 2
),
daily AS (
    SELECT DATE(ts) AS day, SUM(delta) AS net FROM ev GROUP BY DATE(ts)
),
run AS (
    SELECT day, SUM(net) OVER (ORDER BY day) AS waiting_at_day_end FROM daily
)
SELECT day, waiting_at_day_end
FROM run
WHERE day >= '2026-06-01'
ORDER BY day;
