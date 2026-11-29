-- id: f_eq_null_region_count
-- split: heldout3
-- category: null_comparison
-- label: faulty
-- ordered: no
-- fault: region = NULL is never true, so the count is always 0.
-- evidence: alias customers_missing_region + '= NULL' comparison
-- reference: reference/f_eq_null_region_count.sql
SELECT COUNT(*) AS customers_missing_region FROM customers WHERE region = NULL
