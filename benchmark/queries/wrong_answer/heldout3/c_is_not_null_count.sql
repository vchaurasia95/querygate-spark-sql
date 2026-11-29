-- id: c_is_not_null_count
-- split: heldout3
-- category: null_comparison
-- label: correct
-- ordered: no
-- fault: none
-- evidence: IS NOT NULL used correctly
-- reference: reference/c_is_not_null_count.sql
SELECT COUNT(*) AS orders_with_coupon FROM orders WHERE coupon IS NOT NULL
