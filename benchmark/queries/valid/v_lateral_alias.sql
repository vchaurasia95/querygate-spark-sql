-- id: v_lateral_alias
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: lateral column alias (Spark 3.4+)
SELECT age * 2 AS a2, a2 + 1 AS a3 FROM users
