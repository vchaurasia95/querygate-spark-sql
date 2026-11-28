-- id: h2_unknown_qualifier
-- split: heldout2
-- category: alias_resolution
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: qualifier x does not name any table in FROM
-- fault_token: x.id|x
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT x.id FROM users u
