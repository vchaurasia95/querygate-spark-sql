-- id: h2_v_window_subquery
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (window computed in a subquery, filtered outside)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT * FROM (SELECT customer_id, RANK() OVER (ORDER BY amount DESC) AS r FROM orders) WHERE r = 1
