-- id: f_count_col_amount
-- split: heldout3
-- category: count_nulls
-- label: faulty
-- ordered: no
-- fault: COUNT(amount) skips orders with a NULL amount, so order_count is too low.
-- evidence: alias order_count over COUNT(amount) instead of COUNT(*)
-- reference: reference/f_count_col_amount.sql
SELECT customer_id, COUNT(amount) AS order_count FROM orders GROUP BY customer_id
