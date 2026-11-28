-- id: c_comma_join_with_where
-- split: heldout3
-- category: cartesian_join
-- label: correct
-- ordered: no
-- fault: none
-- evidence: comma join with the predicate in WHERE
-- reference: reference/c_comma_join_with_where.sql
SELECT p.category, SUM(oi.qty * oi.unit_price) AS revenue_by_category FROM order_items oi, products p WHERE oi.product_id = p.product_id GROUP BY p.category
