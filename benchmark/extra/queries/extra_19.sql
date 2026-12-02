-- id: extra_19
-- split: extra1
-- category: group_by
-- label: correct
-- expected_ansi_on: OK
-- fault: none
SELECT customer_id, status, COUNT(*)
FROM orders
GROUP BY customer_id, status
