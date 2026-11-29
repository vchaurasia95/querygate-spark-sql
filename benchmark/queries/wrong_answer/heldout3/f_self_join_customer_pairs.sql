-- id: f_self_join_customer_pairs
-- split: heldout3
-- category: self_join_pairs
-- label: faulty
-- ordered: no
-- fault: Self-join on region without an inequality pairs each customer with itself and lists every pair twice.
-- evidence: CTE customer_pairs_same_region + self-join with only an equality predicate
-- reference: reference/f_self_join_customer_pairs.sql
WITH customer_pairs_same_region AS (SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region) SELECT * FROM customer_pairs_same_region
