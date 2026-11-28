-- id: h_v_try_cast
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (try_cast returns NULL)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT try_cast(amount_str AS INT) AS amt FROM events
