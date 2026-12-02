-- id: extra_04
-- split: extra1
-- category: limit_no_order
-- label: warning
-- expected_ansi_on: OK
-- fault: LIMIT without ORDER BY: result rows are arbitrary
-- notes: Non-deterministic rather than wrong; a warning is the expected verdict.
SELECT * FROM events LIMIT 100
