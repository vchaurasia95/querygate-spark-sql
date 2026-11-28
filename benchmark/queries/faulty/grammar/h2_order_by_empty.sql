-- id: h2_order_by_empty
-- split: heldout2
-- category: grammar
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: ORDER BY has no expression
-- fault_token: order by
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT id FROM users ORDER BY
