-- id: f_self_join_product_pairs
-- split: heldout3
-- category: self_join_pairs
-- label: faulty
-- ordered: no
-- fault: Self-join on category without an inequality includes self-pairs and both orderings.
-- evidence: CTE product_pairs_same_category + self-join with only an equality predicate
-- reference: reference/f_self_join_product_pairs.sql
WITH product_pairs_same_category AS (SELECT a.name AS product_a, b.name AS product_b FROM products a JOIN products b ON a.category = b.category) SELECT * FROM product_pairs_same_category
