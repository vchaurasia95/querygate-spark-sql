-- reference for c_left_join_filter_in_on
SELECT c.customer_id, (SELECT COUNT(*) FROM orders o WHERE o.customer_id = c.customer_id AND o.status = 'shipped') AS shipped_orders_incl_zero FROM customers c
