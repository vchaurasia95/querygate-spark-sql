-- reference for f_not_in_payments
SELECT o.order_id AS unpaid_orders FROM orders o WHERE NOT EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.order_id)
