-- id: c_top_spenders_desc
-- split: heldout3
-- category: sort_direction
-- label: correct
-- ordered: yes
-- fault: none
-- evidence: descending sort under a top alias
-- reference: reference/c_top_spenders_desc.sql
WITH top_2_customers_by_spend AS (SELECT customer_id, SUM(amount) AS total FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY total DESC LIMIT 2) SELECT * FROM top_2_customers_by_spend ORDER BY total
