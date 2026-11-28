-- id: v_join
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT c.name, SUM(o.amount) AS total FROM customers c JOIN orders o ON c.customer_id = o.customer_id GROUP BY c.name
