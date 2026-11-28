-- id: h_round_arity
-- split: heldout
-- category: function_args
-- label: faulty
-- intended_fault: round takes at most two arguments
-- fault_token: round|argument
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT round(age, 1, 2) FROM users
