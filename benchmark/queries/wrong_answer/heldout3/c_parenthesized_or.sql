-- id: c_parenthesized_or
-- split: heldout3
-- category: boolean_precedence
-- label: correct
-- ordered: no
-- fault: none
-- evidence: explicit parentheses around OR
-- reference: reference/c_parenthesized_or.sql
SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND (customer_id = 1 OR customer_id = 2)
