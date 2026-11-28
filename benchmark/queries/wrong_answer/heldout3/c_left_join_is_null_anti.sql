-- id: c_left_join_is_null_anti
-- split: heldout3
-- category: left_join_filter
-- label: correct
-- ordered: no
-- fault: none
-- evidence: WHERE right.key IS NULL anti-join pattern
-- reference: reference/c_left_join_is_null_anti.sql
SELECT c.customer_id AS customers_without_orders FROM customers c LEFT JOIN orders o ON o.customer_id = c.customer_id WHERE o.order_id IS NULL
