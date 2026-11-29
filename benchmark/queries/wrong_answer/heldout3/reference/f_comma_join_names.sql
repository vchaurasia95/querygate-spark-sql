-- reference for f_comma_join_names
SELECT o.order_id, c.name AS customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id
