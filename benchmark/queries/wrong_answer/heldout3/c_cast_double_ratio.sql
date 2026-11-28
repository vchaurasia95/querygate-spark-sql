-- id: c_cast_double_ratio
-- split: heldout3
-- category: integer_division
-- label: correct
-- ordered: no
-- fault: none
-- evidence: CAST to DOUBLE before division
-- reference: reference/c_cast_double_ratio.sql
SELECT event_id, CAST(score_num AS DOUBLE) / score_den AS score_ratio FROM events WHERE score_den <> 0
