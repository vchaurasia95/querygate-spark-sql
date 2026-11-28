-- id: h_regexp_col_bad_pattern
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: regex has an unclosed group
-- fault_token: regexp_extract|regex|(
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
-- notes: pattern applied to a column
SELECT regexp_extract(payload, '(order [0-9]+', 1) AS n FROM events
