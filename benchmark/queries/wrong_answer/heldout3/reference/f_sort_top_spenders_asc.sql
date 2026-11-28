-- reference for f_sort_top_spenders_asc
WITH top_2_customers_by_spend AS (SELECT customer_id, SUM(amount) AS total FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY total DESC LIMIT 2) SELECT * FROM top_2_customers_by_spend ORDER BY total
