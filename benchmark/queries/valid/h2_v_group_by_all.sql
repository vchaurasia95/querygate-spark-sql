-- id: h2_v_group_by_all
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (GROUP BY ALL, Spark 3.4+)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id, SUM(amount) AS total FROM orders GROUP BY ALL
