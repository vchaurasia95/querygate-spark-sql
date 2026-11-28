-- id: map_odd
-- split: dev
-- category: function_args
-- label: faulty
-- intended_fault: MAP needs an even number of arguments
-- fault_token: map
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
-- notes: crashed SQLGlot in v0.1
SELECT MAP('k1', 1, 'k2') AS bad_map
