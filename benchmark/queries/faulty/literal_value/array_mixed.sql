-- id: array_mixed
-- split: dev
-- category: literal_value
-- label: faulty
-- intended_fault: 'two' cannot be cast to the array element type
-- fault_token: two|array
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: constant-folded
SELECT ARRAY(1, 'two', 3) AS bad_nums
