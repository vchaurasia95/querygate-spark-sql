-- id: f_fanout_items_sum
-- split: heldout3
-- category: fan_out
-- label: faulty
-- ordered: no
-- fault: Joining order_items repeats each order per line, so SUM(o.amount) double counts multi-line orders (and drops orders without lines).
-- evidence: SUM of an order-level column (o.amount) after joining a child table (order_items); alias total_order_amount
-- reference: reference/f_fanout_items_sum.sql
SELECT o.customer_id, SUM(o.amount) AS total_order_amount FROM orders o JOIN order_items oi ON oi.order_id = o.order_id GROUP BY o.customer_id
