-- id: h2_agg_bare_col
-- split: heldout2
-- category: aggregation
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: customer_id is not aggregated and there is no GROUP BY
-- fault_token: customer_id|group by
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id, COUNT(*) AS n FROM orders
