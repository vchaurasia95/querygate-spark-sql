-- id: h2_rlike_open_bracket
-- split: heldout2
-- category: runtime_value
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: regex has an unclosed character class
-- fault_token: rlike|regex|[
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
SELECT pay_id FROM payments WHERE note RLIKE 'ab[c'
