-- id: c_is_null_coupon
-- split: heldout3
-- category: null_comparison
-- label: correct
-- ordered: no
-- fault: none
-- evidence: IS NULL used correctly
-- reference: reference/c_is_null_coupon.sql
SELECT order_id AS orders_without_coupon FROM orders WHERE coupon IS NULL
