-- id: f_comma_join_revenue
-- split: heldout3
-- category: cartesian_join
-- label: faulty
-- ordered: no
-- fault: Comma join with no predicate multiplies every order line by every product.
-- evidence: alias revenue_by_category + comma join with no join condition
-- reference: reference/f_comma_join_revenue.sql
SELECT p.category, SUM(oi.qty * oi.unit_price) AS revenue_by_category FROM order_items oi, products p GROUP BY p.category
