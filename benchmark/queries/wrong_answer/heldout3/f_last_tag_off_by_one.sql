-- id: f_last_tag_off_by_one
-- split: heldout3
-- category: array_bounds
-- label: faulty
-- ordered: no
-- fault: tags[size(tags)] is one past the end (0-based subscript); it fails under ANSI and is NULL otherwise.
-- evidence: alias last_tag + 0-based subscript at size(tags)
-- reference: reference/f_last_tag_off_by_one.sql
SELECT event_id, tags[size(tags)] AS last_tag FROM events
