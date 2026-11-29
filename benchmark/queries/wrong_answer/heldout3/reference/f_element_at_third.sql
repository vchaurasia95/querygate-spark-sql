-- reference for f_element_at_third
SELECT event_id, try_element_at(tags, 3) AS third_tag FROM events
