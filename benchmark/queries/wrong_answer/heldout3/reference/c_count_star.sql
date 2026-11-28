-- reference for c_count_star
SELECT customer_id, SUM(1) AS order_count FROM orders GROUP BY customer_id
