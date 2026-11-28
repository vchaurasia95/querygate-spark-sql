-- id: h2_date_format_week
-- split: heldout2
-- category: runtime_value
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: week-based pattern letter w is not supported since Spark 3
-- fault_token: date_format|w|week|pattern
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: RUNTIME_FAIL
SELECT date_format(created_ts, 'yyyy-ww') AS wk FROM payments
