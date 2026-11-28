-- id: h_v_cross_join
-- split: heldout
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT u.id, p.name FROM users u CROSS JOIN prod p
