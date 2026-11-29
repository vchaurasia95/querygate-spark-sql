-- reference for f_eq_null_region_count
SELECT COUNT(*) AS customers_missing_region FROM customers WHERE region IS NULL
