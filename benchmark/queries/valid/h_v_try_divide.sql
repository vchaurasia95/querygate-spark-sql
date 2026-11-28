-- id: h_v_try_divide
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (try_divide returns NULL)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT try_divide(amount, id - 1) AS ratio FROM orders
