-- id: d_left_join_where_events
-- split: wrong_dev
-- category: left_join_filter
-- label: faulty
-- ordered: no
-- fault: WHERE e.kind = 'login' drops customers without logins.
-- evidence: LEFT JOIN + alias logins_incl_zero + WHERE filter on the right table
-- reference: reference/d_left_join_where_events.sql
SELECT c.customer_id, COUNT(e.event_id) AS logins_incl_zero FROM customers c LEFT JOIN events e ON e.customer_id = c.customer_id WHERE e.kind = 'login' GROUP BY c.customer_id
