-- reference for f_overflow_doubled_sum
SELECT SUM(CAST(counter AS BIGINT) * 2) AS total_doubled_counter FROM events
