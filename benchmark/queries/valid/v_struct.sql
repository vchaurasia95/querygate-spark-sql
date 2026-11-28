-- id: v_struct
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT STRUCT(1 AS id, 'a' AS name) AS s
