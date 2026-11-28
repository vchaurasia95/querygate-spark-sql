-- id: h_v_join_using
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (USING merges the key)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT name, amount FROM customers JOIN orders USING (customer_id)
