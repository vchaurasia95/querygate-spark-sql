-- reference for c_top_spenders_desc
SELECT customer_id, total FROM (SELECT customer_id, SUM(amount) AS total, RANK() OVER (ORDER BY SUM(amount) DESC) AS r FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id) t WHERE r <= 2 ORDER BY total
