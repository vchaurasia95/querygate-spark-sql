-- id: h2_v_try_divide
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (try_divide returns NULL)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT try_divide(total, divisor) AS per_unit FROM payments
