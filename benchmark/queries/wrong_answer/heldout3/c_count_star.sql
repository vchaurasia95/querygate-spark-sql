-- id: c_count_star
-- split: heldout3
-- category: count_nulls
-- label: correct
-- ordered: no
-- fault: none
-- evidence: COUNT(*) under an order_count alias
-- reference: reference/c_count_star.sql
SELECT customer_id, COUNT(*) AS order_count FROM orders GROUP BY customer_id
