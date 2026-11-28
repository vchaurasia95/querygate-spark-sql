-- id: h2_v_try_element_at
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (try_element_at returns NULL)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT try_element_at(items, pos) AS picked FROM payments
