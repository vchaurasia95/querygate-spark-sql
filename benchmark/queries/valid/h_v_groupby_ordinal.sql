-- id: h_v_groupby_ordinal
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (GROUP BY ordinal)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id, COUNT(*) FROM orders GROUP BY 1
