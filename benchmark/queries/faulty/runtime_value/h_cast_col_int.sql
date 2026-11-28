-- id: h_cast_col_int
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: non-numeric strings in amount_str cannot be cast to INT
-- fault_token: cast|amount_str
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: ANSI-off silent NULL
SELECT event_id, CAST(amount_str AS INT) AS amt FROM events
