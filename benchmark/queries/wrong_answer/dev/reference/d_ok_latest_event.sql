-- reference for d_ok_latest_event
SELECT max_by(event_id, event_ts) AS latest_event_id FROM events
