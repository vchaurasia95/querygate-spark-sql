-- id: select_alias_where
-- split: dev
-- category: alias_resolution
-- label: faulty
-- intended_fault: SELECT alias a2 used in WHERE
-- fault_token: a2
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT age*2 AS a2 FROM users WHERE a2 > 10
