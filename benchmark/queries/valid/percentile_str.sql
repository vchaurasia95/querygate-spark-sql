-- id: percentile_str
-- split: dev
-- category: function_args
-- label: valid
-- intended_fault: none ('0.9' is implicitly cast)
-- fault_token: percentile_approx|0.9
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: near-miss: v0.1 prompt labeled it faulty
SELECT percentile_approx(age, '0.9') FROM users
