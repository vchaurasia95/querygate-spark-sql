-- id: extra_09
-- split: extra1
-- category: left_join_where
-- label: duplicate
-- expected_ansi_on: OK
-- fault: same pattern as extra_01
-- notes: Duplicate of extra_01; reported but excluded from counts.
SELECT *
FROM a
LEFT JOIN b ON a.id = b.id
WHERE b.flag = true
