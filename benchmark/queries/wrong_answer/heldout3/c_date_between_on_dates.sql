-- id: c_date_between_on_dates
-- split: heldout3
-- category: date_range
-- label: correct
-- ordered: no
-- fault: none
-- evidence: BETWEEN on DATE values (both ends inclusive by day)
-- reference: reference/c_date_between_on_dates.sql
SELECT order_id AS orders_in_july FROM orders WHERE to_date(order_ts) BETWEEN DATE '2025-07-01' AND DATE '2025-07-31'
