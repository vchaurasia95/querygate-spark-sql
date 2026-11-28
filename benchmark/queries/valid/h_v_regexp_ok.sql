-- id: h_v_regexp_ok
-- split: heldout
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT regexp_extract(payload, '([0-9]+)', 1) AS n FROM events
