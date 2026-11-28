-- id: h2_in_list_unclosed
-- split: heldout2
-- category: grammar
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: IN list is missing its closing parenthesis
-- fault_token: in|parenthes
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT id FROM users WHERE id IN (1, 2
