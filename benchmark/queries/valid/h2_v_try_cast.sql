-- id: h2_v_try_cast
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (try_cast returns NULL)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT try_cast(amount_str AS BIGINT) AS amt FROM payments
