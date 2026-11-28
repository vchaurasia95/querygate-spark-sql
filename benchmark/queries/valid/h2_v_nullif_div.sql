-- id: h2_v_nullif_div
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (NULLIF guards the zero divisor)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT pay_id, total / NULLIF(divisor, 0) AS per_unit FROM payments
