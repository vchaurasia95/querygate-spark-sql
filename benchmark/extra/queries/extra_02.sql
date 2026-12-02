-- id: extra_02
-- split: extra1
-- category: not_in_null
-- label: faulty
-- expected_ansi_on: OK
-- fault: NOT IN over a subquery that can return NULL returns no rows
SELECT *
FROM customers
WHERE id NOT IN (SELECT customer_id FROM orders)
