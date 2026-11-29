-- id: f_count_col_region_total
-- split: heldout3
-- category: count_nulls
-- label: faulty
-- ordered: no
-- fault: COUNT(region) skips customers with a NULL region.
-- evidence: alias customer_count over COUNT(region)
-- reference: reference/f_count_col_region_total.sql
SELECT COUNT(region) AS customer_count FROM customers
