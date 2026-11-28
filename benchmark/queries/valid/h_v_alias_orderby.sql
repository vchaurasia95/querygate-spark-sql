-- id: h_v_alias_orderby
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (alias in ORDER BY)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT age * 2 AS dbl FROM users ORDER BY dbl DESC
