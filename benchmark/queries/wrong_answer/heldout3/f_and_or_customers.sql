-- id: f_and_or_customers
-- split: heldout3
-- category: boolean_precedence
-- label: faulty
-- ordered: no
-- fault: AND binds tighter than OR, so customer 2's cancelled order leaks in.
-- evidence: alias shipped_orders_cust_1_or_2 + unparenthesized 'status = ... AND a OR b'
-- reference: reference/f_and_or_customers.sql
SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND customer_id = 1 OR customer_id = 2
