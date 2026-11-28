-- id: f_sort_lowest_price_desc
-- split: heldout3
-- category: sort_direction
-- label: faulty
-- ordered: yes
-- fault: ORDER BY list_price DESC returns the highest-priced product, not the lowest.
-- evidence: alias lowest_priced_product + ORDER BY ... DESC
-- reference: reference/f_sort_lowest_price_desc.sql
SELECT name AS lowest_priced_product, list_price FROM products ORDER BY list_price DESC LIMIT 1
