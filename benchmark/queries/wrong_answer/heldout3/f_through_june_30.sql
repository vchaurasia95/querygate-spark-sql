-- id: f_through_june_30
-- split: heldout3
-- category: date_range
-- label: faulty
-- ordered: no
-- fault: order_ts < '2025-06-30' excludes 30 June itself.
-- evidence: alias orders_through_june_30 + strict < against that same date
-- reference: reference/f_through_june_30.sql
SELECT order_id AS orders_through_june_30 FROM orders WHERE order_ts < '2025-06-30'
