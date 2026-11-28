-- id: h_agg_in_where
-- split: heldout
-- category: aggregation
-- label: faulty
-- intended_fault: aggregate function in WHERE
-- fault_token: sum|where
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id FROM orders WHERE SUM(amount) > 10 GROUP BY customer_id
