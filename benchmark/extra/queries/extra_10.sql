-- id: extra_10
-- split: extra1
-- category: not_exists
-- label: correct
-- expected_ansi_on: OK
-- fault: none
-- notes: Labelled as a bug in the original draft; corrected.
SELECT * FROM customers c
WHERE NOT EXISTS (
  SELECT 1 FROM orders o WHERE o.customer_id = c.id AND o.status IS NULL
)
