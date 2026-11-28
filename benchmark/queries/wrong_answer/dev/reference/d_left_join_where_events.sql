-- reference for d_left_join_where_events
SELECT c.customer_id, COUNT(e.event_id) AS logins_incl_zero FROM customers c LEFT JOIN events e ON e.customer_id = c.customer_id AND e.kind = 'login' GROUP BY c.customer_id
