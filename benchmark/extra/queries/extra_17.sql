-- id: extra_17
-- split: extra1
-- category: left_join_on_filter
-- label: correct
-- expected_ansi_on: OK
-- fault: none
SELECT c.id, o.order_id
FROM customers c
LEFT JOIN orders o
  ON c.id = o.customer_id AND o.status = 'shipped'
