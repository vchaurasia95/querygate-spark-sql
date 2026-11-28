-- id: c_left_join_filter_in_on
-- split: heldout3
-- category: left_join_filter
-- label: correct
-- ordered: no
-- fault: none
-- evidence: right-table filter placed in ON
-- reference: reference/c_left_join_filter_in_on.sql
SELECT c.customer_id, COUNT(o.order_id) AS shipped_orders_incl_zero FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id AND o.status = 'shipped' GROUP BY c.customer_id
