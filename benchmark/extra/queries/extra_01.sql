-- id: extra_01
-- split: extra1
-- category: left_join_where
-- label: faulty
-- expected_ansi_on: OK
-- fault: LEFT JOIN becomes INNER: WHERE filters on the right table (o.status)
SELECT c.id, o.order_id
FROM customers c
LEFT JOIN orders o ON c.id = o.customer_id
WHERE o.status = 'shipped'
