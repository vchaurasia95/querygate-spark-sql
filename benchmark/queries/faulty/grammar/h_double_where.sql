-- id: h_double_where
-- split: heldout
-- category: grammar
-- label: faulty
-- intended_fault: two WHERE clauses
-- fault_token: where
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT name FROM users WHERE age > 30 WHERE id = 1
