-- id: bad_timestamp
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: string is not a timestamp
-- fault_token: invalid timestamp|to_timestamp
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded
SELECT to_timestamp('invalid timestamp')
