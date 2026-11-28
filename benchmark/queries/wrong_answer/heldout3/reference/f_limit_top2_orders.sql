-- reference for f_limit_top2_orders
WITH top_2_orders_by_amount AS (SELECT order_id, amount FROM orders ORDER BY amount DESC LIMIT 2) SELECT * FROM top_2_orders_by_amount ORDER BY amount DESC
