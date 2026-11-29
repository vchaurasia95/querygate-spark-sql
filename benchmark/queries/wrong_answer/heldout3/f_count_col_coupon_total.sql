-- id: f_count_col_coupon_total
-- split: heldout3
-- category: count_nulls
-- label: faulty
-- ordered: no
-- fault: COUNT(coupon) counts only orders with a coupon, not all orders.
-- evidence: alias total_orders over COUNT(coupon)
-- reference: reference/f_count_col_coupon_total.sql
SELECT COUNT(coupon) AS total_orders FROM orders
