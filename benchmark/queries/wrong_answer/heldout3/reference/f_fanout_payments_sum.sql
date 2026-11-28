-- reference for f_fanout_payments_sum
SELECT SUM(o.amount) AS paid_orders_total_amount FROM orders o WHERE EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.order_id)
