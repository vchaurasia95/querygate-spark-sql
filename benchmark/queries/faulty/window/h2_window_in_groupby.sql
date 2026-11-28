-- id: h2_window_in_groupby
-- split: heldout2
-- category: window
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: window function in GROUP BY
-- fault_token: row_number|window|group by
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id FROM orders GROUP BY ROW_NUMBER() OVER (ORDER BY customer_id)
