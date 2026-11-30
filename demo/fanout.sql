SELECT o.customer_id, SUM(o.amount) AS total_order_amount
FROM orders o
JOIN order_items i ON i.order_id = o.order_id
GROUP BY o.customer_id
