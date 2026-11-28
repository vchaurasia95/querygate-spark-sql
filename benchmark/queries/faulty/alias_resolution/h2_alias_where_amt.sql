-- id: h2_alias_where_amt
-- split: heldout2
-- category: alias_resolution
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: SELECT alias amt used in WHERE
-- fault_token: amt|where
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT o.amount AS amt FROM orders o WHERE amt IS NOT NULL
