-- id: join_no_on
-- split: dev
-- category: join_ambiguity
-- label: faulty
-- intended_fault: JOIN without ON; unqualified customer_id exists in both tables
-- fault_token: customer_id|ON
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT customer_id FROM orders JOIN customers
