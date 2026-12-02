-- id: extra_18
-- split: extra1
-- category: not_exists
-- label: correct
-- expected_ansi_on: OK
-- fault: none
SELECT * FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)
