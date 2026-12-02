-- id: extra_05
-- split: extra1
-- category: null_equality
-- label: faulty
-- expected_ansi_on: OK
-- fault: = NULL is never true, so every row is filtered out
SELECT * FROM users WHERE deleted_at = NULL
