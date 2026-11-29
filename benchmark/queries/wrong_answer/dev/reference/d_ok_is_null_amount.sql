-- reference for d_ok_is_null_amount
SELECT order_id AS orders_missing_amount FROM orders WHERE isnull(amount)
