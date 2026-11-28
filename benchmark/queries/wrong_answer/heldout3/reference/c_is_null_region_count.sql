-- reference for c_is_null_region_count
SELECT SUM(CASE WHEN region IS NULL THEN 1 ELSE 0 END) AS customers_missing_region FROM customers
