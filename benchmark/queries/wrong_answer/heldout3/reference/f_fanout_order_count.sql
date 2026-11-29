-- reference for f_fanout_order_count
SELECT c.region, COUNT(DISTINCT o.order_id) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id JOIN order_items oi ON oi.order_id = o.order_id GROUP BY c.region
