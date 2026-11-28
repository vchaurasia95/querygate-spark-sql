-- id: c_explicit_join_names
-- split: heldout3
-- category: cartesian_join
-- label: correct
-- ordered: no
-- fault: none
-- evidence: explicit join condition
-- reference: reference/c_explicit_join_names.sql
SELECT o.order_id, c.name AS customer_name FROM orders o JOIN customers c ON o.customer_id = c.customer_id
