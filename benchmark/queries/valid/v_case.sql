-- id: v_case
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT id, CASE WHEN age > 30 THEN 'senior' ELSE 'junior' END AS band FROM users
