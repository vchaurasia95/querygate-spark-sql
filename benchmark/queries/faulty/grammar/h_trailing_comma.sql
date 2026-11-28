-- id: h_trailing_comma
-- split: heldout
-- category: grammar
-- label: faulty
-- intended_fault: trailing comma before FROM
-- fault_token: comma|from|name
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
-- notes: Spark may parse FROM as a column and fail at analysis instead
SELECT id, name, FROM users
