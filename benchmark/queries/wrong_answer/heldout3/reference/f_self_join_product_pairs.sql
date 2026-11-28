-- reference for f_self_join_product_pairs
WITH product_pairs_same_category AS (SELECT a.name AS product_a, b.name AS product_b FROM products a JOIN products b ON a.category = b.category AND a.product_id < b.product_id) SELECT * FROM product_pairs_same_category
