-- reference for d_ok_left_join_on_events
SELECT c.customer_id, (SELECT COUNT(*) FROM events e WHERE e.customer_id = c.customer_id AND e.kind = 'purchase') AS purchases_incl_zero FROM customers c
