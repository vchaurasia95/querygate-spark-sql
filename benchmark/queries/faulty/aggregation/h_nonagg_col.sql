-- id: h_nonagg_col
-- split: heldout
-- category: aggregation
-- label: faulty
-- intended_fault: amount is neither grouped nor aggregated
-- fault_token: amount|group by
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id, amount, SUM(amount) FROM orders GROUP BY customer_id
