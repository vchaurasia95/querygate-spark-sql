-- id: f_overflow_doubled_sum
-- split: heldout3
-- category: overflow
-- label: faulty
-- ordered: no
-- fault: counter * 2 overflows INT for 2147483647 before the SUM widens it.
-- evidence: alias total_doubled_counter + INT multiplication inside SUM
-- reference: reference/f_overflow_doubled_sum.sql
SELECT SUM(counter * 2) AS total_doubled_counter FROM events
