-- id: h_v_having_alias_sum
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (SELECT alias in HAVING)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY customer_id HAVING total > 1
