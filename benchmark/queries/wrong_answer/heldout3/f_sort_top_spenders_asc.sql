-- id: f_sort_top_spenders_asc
-- split: heldout3
-- category: sort_direction
-- label: faulty
-- ordered: yes
-- fault: ORDER BY total ASC returns the lowest spenders, not the top.
-- evidence: CTE top_2_customers_by_spend + ORDER BY ... ASC
-- reference: reference/f_sort_top_spenders_asc.sql
WITH top_2_customers_by_spend AS (SELECT customer_id, SUM(amount) AS total FROM orders WHERE customer_id IS NOT NULL GROUP BY customer_id ORDER BY total ASC LIMIT 2) SELECT * FROM top_2_customers_by_spend ORDER BY total
