-- id: f_comma_join_names
-- split: heldout3
-- category: cartesian_join
-- label: faulty
-- ordered: no
-- fault: Comma join with no predicate pairs every order with every customer.
-- evidence: alias customer_name + comma join with no join condition
-- reference: reference/f_comma_join_names.sql
SELECT o.order_id, c.name AS customer_name FROM orders o, customers c
