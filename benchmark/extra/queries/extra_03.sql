-- id: extra_03
-- split: extra1
-- category: fan_out
-- label: faulty
-- expected_ansi_on: OK
-- fault: SUM(o.amount) after joining order_items counts each order's amount once per item
SELECT o.order_id, SUM(o.amount) AS total
FROM orders o
JOIN order_items oi ON o.order_id = oi.order_id
GROUP BY o.order_id
