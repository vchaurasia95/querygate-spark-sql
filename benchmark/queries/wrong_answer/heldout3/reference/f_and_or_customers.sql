-- reference for f_and_or_customers
SELECT order_id AS shipped_orders_cust_1_or_2 FROM orders WHERE status = 'shipped' AND (customer_id = 1 OR customer_id = 2)
