SELECT customer_id
FROM customers
WHERE customer_id NOT IN (SELECT referred_by FROM customers)
