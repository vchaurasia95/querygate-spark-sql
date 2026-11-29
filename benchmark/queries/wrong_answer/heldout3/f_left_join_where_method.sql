-- id: f_left_join_where_method
-- split: heldout3
-- category: left_join_filter
-- label: faulty
-- ordered: no
-- fault: WHERE p.method = 'card' turns the LEFT JOIN into an inner join, so orders without card payments disappear instead of showing 0.
-- evidence: LEFT JOIN + coalesce(..., 0) + alias card_paid_or_zero + WHERE filter on the right table
-- reference: reference/f_left_join_where_method.sql
SELECT o.order_id, coalesce(SUM(p.paid), 0) AS card_paid_or_zero FROM orders o LEFT JOIN payments p ON p.order_id = o.order_id WHERE p.method = 'card' GROUP BY o.order_id
