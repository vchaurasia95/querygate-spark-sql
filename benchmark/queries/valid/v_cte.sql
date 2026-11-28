-- id: v_cte
-- split: dev
-- category: valid_control
-- label: valid
-- intended_fault: none
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
WITH big AS (SELECT customer_id, amount FROM orders WHERE amount > 1) SELECT customer_id, COUNT(*) FROM big GROUP BY customer_id
