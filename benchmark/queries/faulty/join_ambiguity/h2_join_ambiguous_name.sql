-- id: h2_join_ambiguous_name
-- split: heldout2
-- category: join_ambiguity
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: name exists in both users and customers
-- fault_token: name
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT name FROM users u JOIN customers c ON u.user_id = c.customer_id
