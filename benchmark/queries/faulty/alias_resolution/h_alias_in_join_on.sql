-- id: h_alias_in_join_on
-- split: heldout
-- category: alias_resolution
-- label: faulty
-- intended_fault: SELECT alias amt used in JOIN ON
-- fault_token: amt|on
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT o.amount AS amt FROM orders o JOIN customers c ON amt > 0 AND o.customer_id = c.customer_id
