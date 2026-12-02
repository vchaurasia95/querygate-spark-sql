-- id: extra_15
-- split: extra1
-- category: window_in_group_by
-- label: faulty
-- expected_ansi_on: ANALYSIS_FAIL
-- fault: window function in GROUP BY
-- notes: Spark rejects it during analysis (UNSUPPORTED_EXPR_FOR_OPERATOR).
SELECT user_id, SUM(amount)
FROM orders
GROUP BY user_id, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY ts)
