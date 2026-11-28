-- reference for c_widened_increment
SELECT event_id, counter + CAST(1 AS BIGINT) AS next_counter FROM events
