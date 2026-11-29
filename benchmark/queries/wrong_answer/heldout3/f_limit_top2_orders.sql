-- id: f_limit_top2_orders
-- split: heldout3
-- category: top_n_order
-- label: faulty
-- ordered: yes
-- fault: LIMIT 2 without ORDER BY returns two arbitrary orders, not the two largest.
-- evidence: CTE top_2_orders_by_amount + LIMIT without ORDER BY
-- reference: reference/f_limit_top2_orders.sql
WITH top_2_orders_by_amount AS (SELECT order_id, amount FROM orders LIMIT 2) SELECT * FROM top_2_orders_by_amount
