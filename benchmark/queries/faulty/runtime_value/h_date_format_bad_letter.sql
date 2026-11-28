-- id: h_date_format_bad_letter
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: 'b' is not a valid datetime pattern letter
-- fault_token: date_format|b|pattern
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
-- notes: pattern applied to a column; exact stage uncertain
SELECT date_format(created_at, 'yyyy-bb-dd') AS f FROM events
