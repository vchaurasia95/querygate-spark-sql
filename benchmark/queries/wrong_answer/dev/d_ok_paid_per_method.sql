-- id: d_ok_paid_per_method
-- split: wrong_dev
-- category: fan_out
-- label: correct
-- ordered: no
-- fault: none
-- evidence: aggregation at the grain of the table
-- reference: reference/d_ok_paid_per_method.sql
SELECT method, SUM(paid) AS total_paid FROM payments GROUP BY method
