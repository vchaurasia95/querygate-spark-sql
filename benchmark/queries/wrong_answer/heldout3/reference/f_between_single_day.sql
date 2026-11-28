-- reference for f_between_single_day
SELECT COUNT(*) AS events_on_2025_07_01 FROM events WHERE to_date(event_ts) = DATE '2025-07-01'
