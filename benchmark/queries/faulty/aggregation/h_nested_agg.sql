-- id: h_nested_agg
-- split: heldout
-- category: aggregation
-- label: faulty
-- intended_fault: aggregate nested inside another aggregate
-- fault_token: max|count|nested
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT MAX(COUNT(*)) FROM orders
