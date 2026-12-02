-- id: extra_08
-- split: extra1
-- category: right_join_where
-- label: faulty
-- expected_ansi_on: OK
-- fault: RIGHT JOIN becomes INNER: WHERE filters on the null-supplying side (o.amount)
SELECT *
FROM orders o
RIGHT JOIN customers c ON o.customer_id = c.id
WHERE o.amount > 100
