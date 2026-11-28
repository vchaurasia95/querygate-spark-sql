-- id: d_ok_is_null_amount
-- split: wrong_dev
-- category: null_comparison
-- label: correct
-- ordered: no
-- fault: none
-- evidence: IS NULL used correctly
-- reference: reference/d_ok_is_null_amount.sql
SELECT order_id AS orders_missing_amount FROM orders WHERE amount IS NULL
