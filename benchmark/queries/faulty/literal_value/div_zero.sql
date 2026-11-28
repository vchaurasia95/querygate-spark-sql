-- id: div_zero
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: division by zero
-- fault_token: /|zero
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded
SELECT 1 / 0
