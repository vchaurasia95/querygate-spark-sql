-- id: h2_v_alias_group_by
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (SELECT alias in GROUP BY)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id AS cid, COUNT(*) AS n FROM orders GROUP BY cid
