-- reference for c_preaggregated_join
SELECT o.customer_id, SUM(o.amount) AS total_order_amount, SUM((SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.order_id)) AS total_lines FROM orders o WHERE EXISTS (SELECT 1 FROM order_items oi WHERE oi.order_id = o.order_id) GROUP BY o.customer_id
