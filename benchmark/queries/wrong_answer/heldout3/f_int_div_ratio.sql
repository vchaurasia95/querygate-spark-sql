-- id: f_int_div_ratio
-- split: heldout3
-- category: integer_division
-- label: faulty
-- ordered: no
-- fault: DIV truncates, so score_ratio loses its fractional part.
-- evidence: alias score_ratio computed with integer division (DIV)
-- reference: reference/f_int_div_ratio.sql
SELECT event_id, score_num DIV score_den AS score_ratio FROM events WHERE score_den <> 0
