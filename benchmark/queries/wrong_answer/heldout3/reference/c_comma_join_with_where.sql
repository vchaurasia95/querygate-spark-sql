-- reference for c_comma_join_with_where
SELECT p.category, SUM(oi.qty * oi.unit_price) AS revenue_by_category FROM order_items oi JOIN products p ON oi.product_id = p.product_id GROUP BY p.category
