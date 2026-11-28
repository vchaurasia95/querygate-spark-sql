-- id: d_ok_left_join_on_events
-- split: wrong_dev
-- category: left_join_filter
-- label: correct
-- ordered: no
-- fault: none
-- evidence: right-table filter in ON
-- reference: reference/d_ok_left_join_on_events.sql
SELECT c.customer_id, COUNT(e.event_id) AS purchases_incl_zero FROM customers c LEFT JOIN events e ON e.customer_id = c.customer_id AND e.kind = 'purchase' GROUP BY c.customer_id
