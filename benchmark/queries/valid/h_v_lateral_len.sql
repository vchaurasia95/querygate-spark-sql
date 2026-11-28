-- id: h_v_lateral_len
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (lateral column alias)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT name, LENGTH(name) AS len, len * 2 AS len2 FROM customers
