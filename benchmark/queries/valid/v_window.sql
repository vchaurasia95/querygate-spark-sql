-- id: v_window
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT id, age, RANK() OVER (ORDER BY age DESC) AS r FROM users
