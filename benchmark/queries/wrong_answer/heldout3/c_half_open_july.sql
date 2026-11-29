-- id: c_half_open_july
-- split: heldout3
-- category: date_range
-- label: correct
-- ordered: no
-- fault: none
-- evidence: half-open timestamp range
-- reference: reference/c_half_open_july.sql
SELECT order_id AS orders_in_july FROM orders WHERE order_ts >= TIMESTAMP '2025-07-01 00:00:00' AND order_ts < TIMESTAMP '2025-08-01 00:00:00'
