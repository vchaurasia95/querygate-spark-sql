-- reference for c_not_in_filtered_nulls
SELECT o.order_id AS unpaid_orders FROM orders o WHERE NOT EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.order_id)
