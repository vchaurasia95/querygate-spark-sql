-- id: c_cheapest_asc
-- split: heldout3
-- category: top_n_order
-- label: correct
-- ordered: yes
-- fault: none
-- evidence: ascending sort for a cheapest alias
-- reference: reference/c_cheapest_asc.sql
SELECT name AS cheapest_product, list_price FROM products ORDER BY list_price ASC LIMIT 1
