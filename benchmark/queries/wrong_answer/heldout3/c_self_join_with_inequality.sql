-- id: c_self_join_with_inequality
-- split: heldout3
-- category: self_join_pairs
-- label: correct
-- ordered: no
-- fault: none
-- evidence: self-join with an inequality to drop self-pairs and duplicates
-- reference: reference/c_self_join_with_inequality.sql
WITH customer_pairs_same_region AS (SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region AND a.customer_id < b.customer_id) SELECT * FROM customer_pairs_same_region
