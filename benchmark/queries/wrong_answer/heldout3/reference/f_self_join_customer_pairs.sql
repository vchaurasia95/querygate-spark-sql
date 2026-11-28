-- reference for f_self_join_customer_pairs
WITH customer_pairs_same_region AS (SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region AND a.customer_id < b.customer_id) SELECT * FROM customer_pairs_same_region
