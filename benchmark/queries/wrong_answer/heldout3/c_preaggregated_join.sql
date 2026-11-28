-- id: c_preaggregated_join
-- split: heldout3
-- category: fan_out
-- label: correct
-- ordered: no
-- fault: none
-- evidence: child table pre-aggregated before the join
-- reference: reference/c_preaggregated_join.sql
SELECT o.customer_id, SUM(o.amount) AS total_order_amount, SUM(i.lines) AS total_lines FROM orders o JOIN (SELECT order_id, COUNT(*) AS lines FROM order_items GROUP BY order_id) i ON i.order_id = o.order_id GROUP BY o.customer_id
