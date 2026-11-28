-- id: tinyint_overflow
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: 200 is outside TINYINT range
-- fault_token: 200|tinyint
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded
SELECT CAST(200 AS TINYINT)
