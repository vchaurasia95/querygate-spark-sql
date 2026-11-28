-- id: c_count_distinct_orders
-- split: heldout3
-- category: fan_out
-- label: correct
-- ordered: no
-- fault: none
-- evidence: COUNT(DISTINCT parent key) after a child join
-- reference: reference/c_count_distinct_orders.sql
SELECT c.region, COUNT(DISTINCT o.order_id) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id GROUP BY c.region
