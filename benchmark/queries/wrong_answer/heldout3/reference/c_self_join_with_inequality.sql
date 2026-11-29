-- reference for c_self_join_with_inequality
SELECT a.customer_id AS customer_a, b.customer_id AS customer_b FROM customers a JOIN customers b ON a.region = b.region WHERE a.customer_id < b.customer_id
