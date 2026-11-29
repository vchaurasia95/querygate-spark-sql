-- id: f_limit_cheapest_product
-- split: heldout3
-- category: top_n_order
-- label: faulty
-- ordered: yes
-- fault: LIMIT 1 without ORDER BY returns an arbitrary product, not the cheapest.
-- evidence: alias cheapest_product + LIMIT without ORDER BY
-- reference: reference/f_limit_cheapest_product.sql
SELECT name AS cheapest_product, list_price FROM products LIMIT 1
