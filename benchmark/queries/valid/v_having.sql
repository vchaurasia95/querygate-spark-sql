-- id: v_having
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id FROM orders GROUP BY customer_id HAVING COUNT(*) > 0
