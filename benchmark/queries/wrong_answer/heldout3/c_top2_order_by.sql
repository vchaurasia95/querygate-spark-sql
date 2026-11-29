-- id: c_top2_order_by
-- split: heldout3
-- category: top_n_order
-- label: correct
-- ordered: yes
-- fault: none
-- evidence: ORDER BY ... DESC + LIMIT under a top_2 name
-- reference: reference/c_top2_order_by.sql
WITH top_2_orders_by_amount AS (SELECT order_id, amount FROM orders ORDER BY amount DESC LIMIT 2) SELECT * FROM top_2_orders_by_amount ORDER BY amount DESC
