-- id: c_not_in_filtered_nulls
-- split: heldout3
-- category: not_in_null
-- label: correct
-- ordered: no
-- fault: none
-- evidence: NOT IN with the NULLs filtered out of the subquery
-- reference: reference/c_not_in_filtered_nulls.sql
SELECT order_id AS unpaid_orders FROM orders WHERE order_id NOT IN (SELECT order_id FROM payments WHERE order_id IS NOT NULL)
