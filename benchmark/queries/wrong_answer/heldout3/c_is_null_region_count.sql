-- id: c_is_null_region_count
-- split: heldout3
-- category: null_comparison
-- label: correct
-- ordered: no
-- fault: none
-- evidence: IS NULL used correctly
-- reference: reference/c_is_null_region_count.sql
SELECT COUNT(*) AS customers_missing_region FROM customers WHERE region IS NULL
