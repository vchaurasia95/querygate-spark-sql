-- id: h2_regexp_replace_dangling
-- split: heldout2
-- category: runtime_value
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: regex starts with a dangling quantifier *
-- fault_token: regexp_replace|*|quantifier|regex
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
SELECT regexp_replace(note, '*abc', 'x') AS cleaned FROM payments
