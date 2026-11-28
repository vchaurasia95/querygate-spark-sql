-- id: window_in_where
-- split: dev
-- category: window
-- label: faulty
-- intended_fault: window function in WHERE
-- fault_token: row_number|window|where
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT id FROM users WHERE ROW_NUMBER() OVER (ORDER BY id) = 1
