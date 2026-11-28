-- id: f_fanout_order_count
-- split: heldout3
-- category: fan_out
-- label: faulty
-- ordered: no
-- fault: COUNT(o.order_id) after joining order_items counts order lines, not orders.
-- evidence: COUNT of the parent key after joining a child table; alias order_count
-- reference: reference/f_fanout_order_count.sql
SELECT c.region, COUNT(o.order_id) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id GROUP BY c.region
