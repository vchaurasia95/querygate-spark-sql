-- id: h_case_no_end
-- split: heldout
-- category: grammar
-- label: faulty
-- intended_fault: CASE expression missing END
-- fault_token: case|end
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT CASE WHEN age > 30 THEN 'old' ELSE 'young' FROM users
