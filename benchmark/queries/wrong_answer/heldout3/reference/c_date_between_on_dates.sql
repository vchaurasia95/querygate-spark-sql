-- reference for c_date_between_on_dates
SELECT order_id AS orders_in_july FROM orders WHERE year(order_ts) = 2025 AND month(order_ts) = 7
