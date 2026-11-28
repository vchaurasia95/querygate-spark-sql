-- reference for f_fanout_items_sum
SELECT customer_id, SUM(amount) AS total_order_amount FROM orders GROUP BY customer_id
