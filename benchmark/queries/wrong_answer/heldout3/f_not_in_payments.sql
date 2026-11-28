-- id: f_not_in_payments
-- split: heldout3
-- category: not_in_null
-- label: faulty
-- ordered: no
-- fault: NOT IN over payments.order_id, which contains a NULL (unmatched payment), returns no rows.
-- evidence: alias unpaid_orders + NOT IN over a nullable column
-- reference: reference/f_not_in_payments.sql
SELECT order_id AS unpaid_orders FROM orders WHERE order_id NOT IN (SELECT order_id FROM payments)
