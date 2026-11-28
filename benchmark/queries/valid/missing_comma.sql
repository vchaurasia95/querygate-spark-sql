-- id: missing_comma
-- split: dev
-- category: grammar
-- label: valid
-- intended_fault: none (age is an implicit alias)
-- fault_token: age|comma
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: near-miss: v0.1 prompt labeled it faulty
SELECT name age FROM users
