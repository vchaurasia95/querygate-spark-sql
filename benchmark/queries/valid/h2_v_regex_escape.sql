-- id: h2_v_regex_escape
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (valid regex with escapes)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT regexp_extract(note, '(\\d+)', 1) AS num FROM payments
