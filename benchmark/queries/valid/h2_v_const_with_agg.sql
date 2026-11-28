-- id: h2_v_const_with_agg
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (a constant next to an aggregate needs no GROUP BY)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT 'all orders' AS label, COUNT(*) AS n FROM orders
