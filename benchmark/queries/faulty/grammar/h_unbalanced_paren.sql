-- id: h_unbalanced_paren
-- split: heldout
-- category: grammar
-- label: faulty
-- intended_fault: missing closing parenthesis
-- fault_token: parenthes|(
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT name FROM users WHERE (age > 30 AND id < 10
