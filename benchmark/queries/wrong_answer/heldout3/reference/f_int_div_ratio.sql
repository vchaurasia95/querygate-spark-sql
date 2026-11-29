-- reference for f_int_div_ratio
SELECT event_id, CAST(score_num AS DOUBLE) / score_den AS score_ratio FROM events WHERE score_den <> 0
