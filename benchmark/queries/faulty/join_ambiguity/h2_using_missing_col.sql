-- id: h2_using_missing_col
-- split: heldout2
-- category: join_ambiguity
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: USING column order_id does not exist in users
-- fault_token: using|order_id
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT u.id FROM users u JOIN orders o USING (order_id)
