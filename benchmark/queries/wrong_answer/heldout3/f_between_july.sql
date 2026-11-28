-- id: f_between_july
-- split: heldout3
-- category: date_range
-- label: faulty
-- ordered: no
-- fault: BETWEEN with a date-only upper bound stops at 2025-07-31 00:00:00 and misses later orders that day.
-- evidence: alias orders_in_july + BETWEEN on a timestamp column with '2025-07-31' as upper bound
-- reference: reference/f_between_july.sql
SELECT order_id AS orders_in_july FROM orders WHERE order_ts BETWEEN '2025-07-01' AND '2025-07-31'
