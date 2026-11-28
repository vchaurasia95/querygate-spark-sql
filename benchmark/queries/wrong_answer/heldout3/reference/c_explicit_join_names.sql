-- reference for c_explicit_join_names
SELECT o.order_id, c.name AS customer_name FROM orders o, customers c WHERE o.customer_id = c.customer_id
