-- id: h_v_implicit_alias_agg
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (implicit aliases)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id cid, SUM(amount) total FROM orders GROUP BY customer_id
