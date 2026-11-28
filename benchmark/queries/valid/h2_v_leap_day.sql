-- id: h2_v_leap_day
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (2024-02-29 exists)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT CAST('2024-02-29' AS DATE) AS d
