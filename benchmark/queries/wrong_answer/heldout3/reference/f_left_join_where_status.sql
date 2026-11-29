-- reference for f_left_join_where_status
SELECT c.customer_id, COUNT(o.order_id) AS shipped_orders_incl_zero FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'shipped' GROUP BY c.customer_id
