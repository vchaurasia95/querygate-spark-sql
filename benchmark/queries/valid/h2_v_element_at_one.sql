-- id: h2_v_element_at_one
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (index 1 is in bounds)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT element_at(items, 1) AS first_item FROM payments
