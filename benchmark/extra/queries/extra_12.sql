-- id: extra_12
-- split: extra1
-- category: datetime_pattern
-- label: faulty
-- expected_ansi_on: RUNTIME_FAIL
-- fault: to_timestamp input does not match the pattern
-- notes: ANSI on: CANNOT_PARSE_TIMESTAMP. ANSI off: returns NULL. No FROM, so EXPLAIN already fails with ANSI on.
SELECT to_timestamp('2024-01-01', 'yyyy-MM-dd HH:mm:ss')
