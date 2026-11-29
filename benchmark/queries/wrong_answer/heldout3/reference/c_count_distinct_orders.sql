-- reference for c_count_distinct_orders
SELECT c.region, COUNT(*) AS order_count FROM customers c JOIN orders o ON o.customer_id = c.customer_id WHERE o.order_id IN (SELECT order_id FROM order_items) GROUP BY c.region
