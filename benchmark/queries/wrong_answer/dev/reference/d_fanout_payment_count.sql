-- reference for d_fanout_payment_count
SELECT o.customer_id, COUNT(DISTINCT o.order_id) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id GROUP BY o.customer_id
