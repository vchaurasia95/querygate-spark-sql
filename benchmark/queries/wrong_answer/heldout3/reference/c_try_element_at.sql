-- reference for c_try_element_at
SELECT event_id, CASE WHEN size(tags) >= 3 THEN tags[2] END AS third_tag FROM events
