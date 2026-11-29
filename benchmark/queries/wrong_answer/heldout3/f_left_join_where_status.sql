-- id: f_left_join_where_status
-- split: heldout3
-- category: left_join_filter
-- label: faulty
-- ordered: no
-- fault: WHERE o.status = 'shipped' removes the NULL-extended rows, so customers with no shipped orders disappear.
-- evidence: LEFT JOIN + alias shipped_orders_incl_zero + WHERE filter on the right table
-- reference: reference/f_left_join_where_status.sql
SELECT c.customer_id, COUNT(o.order_id) AS shipped_orders_incl_zero FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.status = 'shipped' GROUP BY c.customer_id
