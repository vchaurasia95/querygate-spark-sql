-- reference for c_not_exists_orders
SELECT c.customer_id AS customers_without_orders FROM customers c LEFT ANTI JOIN orders o ON o.customer_id = c.customer_id
