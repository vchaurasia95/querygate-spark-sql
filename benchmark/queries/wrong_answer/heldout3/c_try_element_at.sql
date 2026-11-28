-- id: c_try_element_at
-- split: heldout3
-- category: array_bounds
-- label: correct
-- ordered: no
-- fault: none
-- evidence: try_element_at for a possibly missing element
-- reference: reference/c_try_element_at.sql
SELECT event_id, try_element_at(tags, 3) AS third_tag FROM events
