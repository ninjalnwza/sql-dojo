-- Project 2 reference solution. Try the project first; read this only to compare.
-- Business rule used throughout: an order is ON TIME when its last shipment date <= due_date.
-- "Fully shipped" = the shipments add up to qty_ordered (status is not trusted, see Q1).

-- Q1. Can status be trusted? Compare it with what the shipments say.
WITH shipped AS (
    SELECT order_id, SUM(qty_shipped) AS qty_shipped FROM shipments GROUP BY order_id
)
SELECT o.status,
       CASE WHEN s.order_id IS NULL THEN 'no shipment'
            WHEN s.qty_shipped = o.qty_ordered THEN 'fully shipped'
            ELSE 'partly shipped' END AS shipment_state,
       COUNT(*) AS n_orders
FROM orders o
LEFT JOIN shipped s ON s.order_id = o.order_id
GROUP BY o.status, shipment_state
ORDER BY o.status, shipment_state;

-- Q2. OTD by region (fully shipped orders)
WITH done AS (
    SELECT o.order_id, o.customer_id, o.product_id, o.due_date, o.qty_ordered, o.unit_price,
           MAX(s.ship_date) AS last_ship
    FROM orders o
    JOIN shipments s ON s.order_id = o.order_id
    GROUP BY o.order_id
    HAVING SUM(s.qty_shipped) = o.qty_ordered
)
SELECT c.region, COUNT(*) AS n_orders,
       ROUND(100.0 * SUM(CASE WHEN d.last_ship <= d.due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS otd_pct
FROM done d
JOIN customers c ON c.customer_id = d.customer_id
GROUP BY c.region
ORDER BY otd_pct;

-- Q3. Customer scorecard: worst five by OTD among customers with at least 20 fully shipped orders
WITH done AS (
    SELECT o.order_id, o.customer_id, o.due_date, o.qty_ordered * o.unit_price AS value,
           MAX(s.ship_date) AS last_ship
    FROM orders o
    JOIN shipments s ON s.order_id = o.order_id
    GROUP BY o.order_id
    HAVING SUM(s.qty_shipped) = o.qty_ordered
)
SELECT c.customer_name, c.region,
       COUNT(*) AS n_orders,
       ROUND(100.0 * SUM(CASE WHEN d.last_ship <= d.due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS otd_pct,
       ROUND(AVG(CASE WHEN d.last_ship > d.due_date
                      THEN julianday(d.last_ship) - julianday(d.due_date) END), 1) AS avg_days_late_when_late,
       ROUND(SUM(d.value), 0) AS revenue
FROM done d
JOIN customers c ON c.customer_id = d.customer_id
GROUP BY c.customer_id, c.customer_name, c.region
HAVING COUNT(*) >= 20
ORDER BY otd_pct, c.customer_name
LIMIT 5;

-- Q4. Customer or product? OTD by family, for all customers and without the three worst customers
WITH done AS (
    SELECT o.order_id, o.customer_id, o.product_id, o.due_date, MAX(s.ship_date) AS last_ship
    FROM orders o
    JOIN shipments s ON s.order_id = o.order_id
    GROUP BY o.order_id
    HAVING SUM(s.qty_shipped) = o.qty_ordered
),
worst AS (
    SELECT customer_id
    FROM done
    GROUP BY customer_id
    HAVING COUNT(*) >= 20
    ORDER BY 1.0 * SUM(CASE WHEN last_ship <= due_date THEN 1 ELSE 0 END) / COUNT(*)
    LIMIT 3
)
SELECT p.family,
       ROUND(100.0 * SUM(CASE WHEN d.last_ship <= d.due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS otd_all,
       ROUND(100.0 * SUM(CASE WHEN d.customer_id NOT IN (SELECT customer_id FROM worst) AND d.last_ship <= d.due_date THEN 1 ELSE 0 END)
                   / SUM(CASE WHEN d.customer_id NOT IN (SELECT customer_id FROM worst) THEN 1 ELSE 0 END), 1) AS otd_without_worst3
FROM done d
JOIN products p ON p.product_id = d.product_id
GROUP BY p.family
ORDER BY otd_all;

-- Q5. Monthly OTD trend by due month (fully shipped orders)
WITH done AS (
    SELECT o.order_id, o.due_date, MAX(s.ship_date) AS last_ship
    FROM orders o
    JOIN shipments s ON s.order_id = o.order_id
    GROUP BY o.order_id
    HAVING SUM(s.qty_shipped) = o.qty_ordered
)
SELECT strftime('%Y-%m', due_date) AS due_month, COUNT(*) AS n_orders,
       ROUND(100.0 * SUM(CASE WHEN last_ship <= due_date THEN 1 ELSE 0 END) / COUNT(*), 1) AS otd_pct
FROM done
GROUP BY strftime('%Y-%m', due_date)
ORDER BY due_month;

-- Q6. Past-due backlog on 2026-06-30: not cancelled, not fully shipped, due date already passed
WITH shipped AS (
    SELECT order_id, SUM(qty_shipped) AS qty_shipped FROM shipments GROUP BY order_id
)
SELECT c.region,
       COUNT(*) AS n_orders,
       SUM(o.qty_ordered - COALESCE(s.qty_shipped, 0)) AS units_outstanding,
       ROUND(SUM((o.qty_ordered - COALESCE(s.qty_shipped, 0)) * o.unit_price), 0) AS value_outstanding
FROM orders o
JOIN customers c    ON c.customer_id = o.customer_id
LEFT JOIN shipped s ON s.order_id = o.order_id
WHERE o.status <> 'Cancelled'
  AND o.due_date < '2026-06-30'
  AND COALESCE(s.qty_shipped, 0) < o.qty_ordered
GROUP BY c.region
ORDER BY c.region;
