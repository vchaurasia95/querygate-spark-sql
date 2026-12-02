-- id: extra_11
-- split: extra1
-- category: element_at_zero
-- label: faulty
-- expected_ansi_on: RUNTIME_FAIL
-- fault: element_at index 0 (arrays are 1-based)
-- notes: No FROM, so Spark constant-folds it and EXPLAIN already fails.
SELECT element_at(array(10, 20, 30), 0)
