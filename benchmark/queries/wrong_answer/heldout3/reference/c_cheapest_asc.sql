-- reference for c_cheapest_asc
SELECT name AS cheapest_product, list_price FROM products WHERE list_price = (SELECT MIN(list_price) FROM products)
