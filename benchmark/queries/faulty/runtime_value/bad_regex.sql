-- id: bad_regex
-- split: dev
-- category: runtime_value
-- label: faulty
-- intended_fault: unclosed character class in regex
-- fault_token: rlike|regex|[
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
-- notes: pattern applied to a column: survives constant folding
SELECT name FROM users WHERE name RLIKE '['
