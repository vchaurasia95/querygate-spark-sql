-- id: f_neq_null_coupon_count
-- split: heldout3
-- category: null_comparison
-- label: faulty
-- ordered: no
-- fault: coupon <> NULL is never true, so the count is always 0.
-- evidence: alias orders_with_coupon + '<> NULL' comparison
-- reference: reference/f_neq_null_coupon_count.sql
SELECT COUNT(*) AS orders_with_coupon FROM orders WHERE coupon <> NULL
