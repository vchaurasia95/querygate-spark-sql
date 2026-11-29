-- reference for f_and_or_regions
SELECT customer_id AS gold_customers_eu_or_us FROM customers WHERE tier = 'gold' AND (region = 'EU' OR region = 'US')
