-- reference for c_half_open_july
SELECT order_id AS orders_in_july FROM orders WHERE date_format(order_ts, 'yyyy-MM') = '2025-07'
