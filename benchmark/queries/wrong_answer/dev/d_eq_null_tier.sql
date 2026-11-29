-- id: d_eq_null_tier
-- split: wrong_dev
-- category: null_comparison
-- label: faulty
-- ordered: no
-- fault: tier = NULL is never true.
-- evidence: alias customers_without_tier + '= NULL'
-- reference: reference/d_eq_null_tier.sql
SELECT customer_id AS customers_without_tier FROM customers WHERE tier = NULL
