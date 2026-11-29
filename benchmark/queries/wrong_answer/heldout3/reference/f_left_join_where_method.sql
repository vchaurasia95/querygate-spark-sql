-- reference for f_left_join_where_method
SELECT o.order_id, coalesce(SUM(p.paid), 0) AS card_paid_or_zero FROM orders o LEFT JOIN payments p ON p.order_id = o.order_id AND p.method = 'card' GROUP BY o.order_id
