-- reference for f_eq_null_coupon
SELECT order_id AS orders_without_coupon FROM orders WHERE coupon IS NULL
