-- id: h2_v_date_format_ok
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (valid datetime pattern)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT date_format(created_ts, 'yyyy-MM-dd HH:mm:ss') AS f FROM payments
