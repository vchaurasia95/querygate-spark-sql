-- id: h_to_date_col
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: ts_str values do not match the format (month 13)
-- fault_token: to_date|ts_str
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: ANSI-off silent NULL
SELECT to_date(ts_str, 'yyyy-MM-dd HH:mm') AS d FROM events
