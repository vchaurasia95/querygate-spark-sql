-- id: invalid_date
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: February 30 does not exist
-- fault_token: 2025-02-30|date
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded: fails EXPLAIN under ANSI
SELECT CAST('2025-02-30' AS DATE)
