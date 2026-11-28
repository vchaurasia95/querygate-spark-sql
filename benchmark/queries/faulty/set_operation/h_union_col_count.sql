-- id: h_union_col_count
-- split: heldout
-- category: set_operation
-- label: faulty
-- intended_fault: UNION branches have 2 and 1 columns
-- fault_token: union|column
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT id, name FROM users UNION ALL SELECT order_id FROM orders
