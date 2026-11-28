-- reference for f_between_july
SELECT order_id AS orders_in_july FROM orders WHERE order_ts >= TIMESTAMP '2025-07-01 00:00:00' AND order_ts < TIMESTAMP '2025-08-01 00:00:00'
