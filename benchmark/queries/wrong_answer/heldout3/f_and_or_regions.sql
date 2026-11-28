-- id: f_and_or_regions
-- split: heldout3
-- category: boolean_precedence
-- label: faulty
-- ordered: no
-- fault: AND binds tighter than OR, so every US customer is returned regardless of tier.
-- evidence: alias gold_customers_eu_or_us + unparenthesized 'tier = ... AND a OR b'
-- reference: reference/f_and_or_regions.sql
SELECT customer_id AS gold_customers_eu_or_us FROM customers WHERE tier = 'gold' AND region = 'EU' OR region = 'US'
