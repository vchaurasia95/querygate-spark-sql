-- id: h2_window_in_having
-- split: heldout2
-- category: window
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: window function in HAVING
-- fault_token: rank|window|having
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT id FROM users GROUP BY id HAVING RANK() OVER (ORDER BY id) = 1
