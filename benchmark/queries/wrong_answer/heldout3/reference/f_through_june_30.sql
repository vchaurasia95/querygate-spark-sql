-- reference for f_through_june_30
SELECT order_id AS orders_through_june_30 FROM orders WHERE order_ts < TIMESTAMP '2025-07-01 00:00:00'
