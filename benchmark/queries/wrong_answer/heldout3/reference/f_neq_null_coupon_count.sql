-- reference for f_neq_null_coupon_count
SELECT COUNT(*) AS orders_with_coupon FROM orders WHERE coupon IS NOT NULL
