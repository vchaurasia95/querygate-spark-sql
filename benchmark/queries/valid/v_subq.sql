-- id: v_subq
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT name FROM users WHERE id IN (SELECT customer_id FROM orders)
