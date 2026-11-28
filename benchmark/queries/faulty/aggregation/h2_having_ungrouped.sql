-- id: h2_having_ungrouped
-- split: heldout2
-- category: aggregation
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: HAVING uses amount, which is neither grouped nor aggregated
-- fault_token: having|amount
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id, SUM(amount) FROM orders GROUP BY customer_id HAVING amount > 1
