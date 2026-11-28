-- id: h_int_overflow_col
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: age * 100000000 overflows INT
-- fault_token: overflow|age
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: ANSI-off silent wraparound
SELECT id, age * 100000000 AS big FROM users
