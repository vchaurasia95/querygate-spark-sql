-- reference for d_latest_event_no_order
SELECT event_id AS latest_event_id FROM events ORDER BY event_ts DESC LIMIT 1
