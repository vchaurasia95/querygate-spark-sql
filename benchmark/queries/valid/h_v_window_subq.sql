-- id: h_v_window_subq
-- split: heldout
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (window filtered in an outer query)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT id FROM (SELECT id, ROW_NUMBER() OVER (ORDER BY id) AS rn FROM users) t WHERE rn = 1
