-- reference for c_parenthesized_or
SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND customer_id IN (1, 2)
