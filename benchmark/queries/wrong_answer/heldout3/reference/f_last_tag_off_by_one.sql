-- reference for f_last_tag_off_by_one
SELECT event_id, try_element_at(tags, -1) AS last_tag FROM events
