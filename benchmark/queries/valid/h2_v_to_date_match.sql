-- id: h2_v_to_date_match
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (pattern matches the data)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT to_date(created_str, 'dd/MM/yyyy') AS d FROM payments
