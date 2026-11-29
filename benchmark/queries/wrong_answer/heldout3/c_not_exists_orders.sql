-- id: c_not_exists_orders
-- split: heldout3
-- category: not_in_null
-- label: correct
-- ordered: no
-- fault: none
-- evidence: NOT EXISTS instead of NOT IN
-- reference: reference/c_not_exists_orders.sql
SELECT c.customer_id AS customers_without_orders FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.customer_id)
