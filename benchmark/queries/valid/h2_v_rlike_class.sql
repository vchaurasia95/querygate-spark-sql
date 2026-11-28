-- id: h2_v_rlike_class
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (valid regex)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT pay_id FROM payments WHERE note RLIKE '^[a-z]+\\s[0-9]{2}$'
