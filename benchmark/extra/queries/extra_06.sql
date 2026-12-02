-- id: extra_06
-- split: extra1
-- category: missing_group_by
-- label: faulty
-- expected_ansi_on: ANALYSIS_FAIL
-- fault: non-aggregated columns with an aggregate and no GROUP BY
-- notes: Spark rejects it during analysis (MISSING_GROUP_BY).
SELECT customer_id, COUNT(*) AS cnt, status
FROM orders
