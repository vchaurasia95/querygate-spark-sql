-- reference for c_exists_paid_total
SELECT SUM(amount) AS paid_orders_total_amount FROM orders WHERE order_id IN (SELECT order_id FROM payments WHERE order_id IS NOT NULL)
