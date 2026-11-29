-- id: f_eq_null_coupon
-- split: heldout3
-- category: null_comparison
-- label: faulty
-- ordered: no
-- fault: coupon = NULL is never true, so no orders are returned.
-- evidence: alias orders_without_coupon + '= NULL' comparison
-- reference: reference/f_eq_null_coupon.sql
SELECT order_id AS orders_without_coupon FROM orders WHERE coupon = NULL
