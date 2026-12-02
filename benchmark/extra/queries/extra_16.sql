-- id: extra_16
-- split: extra1
-- category: running_total
-- label: correct
-- expected_ansi_on: OK
-- fault: none: a normal running total
-- notes: Labelled as a bug in the original draft; corrected.
SELECT *,
       SUM(amount) OVER (ORDER BY ts ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running_total
FROM orders
