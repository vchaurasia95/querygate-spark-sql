-- reference for c_left_join_is_null_anti
SELECT c.customer_id AS customers_without_orders FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)
