-- id: cast_abc_int
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: 'abc' is not a number
-- fault_token: abc|int
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded
SELECT CAST('abc' AS INT)
