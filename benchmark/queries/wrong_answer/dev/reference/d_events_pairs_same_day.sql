-- reference for d_events_pairs_same_day
SELECT a.event_id AS event_a, b.event_id AS event_b FROM events a JOIN events b ON to_date(a.event_ts) = to_date(b.event_ts) AND a.event_id < b.event_id
