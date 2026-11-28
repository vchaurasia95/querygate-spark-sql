-- reference for f_overflow_increment
SELECT event_id, CAST(counter AS BIGINT) + 1 AS next_counter FROM events
