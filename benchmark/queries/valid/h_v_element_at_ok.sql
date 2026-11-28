-- id: h_v_element_at_ok
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (index within bounds)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT element_at(split(tags, ','), 2) AS t FROM events
