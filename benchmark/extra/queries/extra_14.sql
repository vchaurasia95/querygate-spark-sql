-- id: extra_14
-- split: extra1
-- category: divide_by_zero
-- label: faulty
-- expected_ansi_on: RUNTIME_FAIL
-- fault: amount / quantity when quantity is 0
-- notes: Data-dependent. ANSI on: DIVIDE_BY_ZERO. ANSI off: NULL.
SELECT amount / quantity FROM sales
