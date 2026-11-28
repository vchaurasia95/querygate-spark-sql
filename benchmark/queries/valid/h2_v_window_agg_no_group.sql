-- id: h2_v_window_agg_no_group
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (window aggregate, not a grouped aggregate)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT customer_id, SUM(amount) OVER () AS grand_total FROM orders
