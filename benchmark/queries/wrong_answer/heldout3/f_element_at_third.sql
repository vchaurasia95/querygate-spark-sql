-- id: f_element_at_third
-- split: heldout3
-- category: array_bounds
-- label: faulty
-- ordered: no
-- fault: element_at(tags, 3) fails under ANSI for events with fewer than 3 tags.
-- evidence: alias third_tag + element_at with a literal index on an array of unknown length
-- reference: reference/f_element_at_third.sql
SELECT event_id, element_at(tags, 3) AS third_tag FROM events
