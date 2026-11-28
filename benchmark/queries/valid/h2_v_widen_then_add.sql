-- id: h2_v_widen_then_add
-- split: heldout2
-- category: near_miss_valid
-- label: valid
-- intended_fault: none (widened to BIGINT before adding)
-- fault_token: 
-- expected_ansi_on: OK
-- expected_ansi_off: OK
SELECT CAST(qty AS BIGINT) + 1 AS next_qty FROM payments
