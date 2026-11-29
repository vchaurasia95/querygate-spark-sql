-- reference for c_cast_double_ratio
SELECT event_id, score_num / score_den AS score_ratio FROM events WHERE score_den != 0
