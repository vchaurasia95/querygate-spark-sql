-- id: agg_no_groupby
-- split: dev
-- category: aggregation
-- label: faulty
-- intended_fault: non-aggregated name without GROUP BY
-- fault_token: name|group by
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT name, COUNT(*) FROM users
