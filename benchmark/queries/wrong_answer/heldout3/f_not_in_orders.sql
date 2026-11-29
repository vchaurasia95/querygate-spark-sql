-- id: f_not_in_orders
-- split: heldout3
-- category: not_in_null
-- label: faulty
-- ordered: no
-- fault: NOT IN over orders.customer_id, which contains a NULL (guest order), returns no rows.
-- evidence: alias customers_without_orders + NOT IN over a foreign-key column that can be NULL
-- reference: reference/f_not_in_orders.sql
SELECT customer_id AS customers_without_orders FROM customers WHERE customer_id NOT IN (SELECT customer_id FROM orders)
