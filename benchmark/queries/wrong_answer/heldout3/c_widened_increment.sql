-- id: c_widened_increment
-- split: heldout3
-- category: overflow
-- label: correct
-- ordered: no
-- fault: none
-- evidence: widened to BIGINT before adding
-- reference: reference/c_widened_increment.sql
SELECT event_id, CAST(counter AS BIGINT) + 1 AS next_counter FROM events
