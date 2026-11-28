-- reference for c_top2_order_by
SELECT order_id, amount FROM (SELECT order_id, amount, ROW_NUMBER() OVER (ORDER BY amount DESC) AS rn FROM orders) t WHERE rn <= 2 ORDER BY amount DESC
