-- reference for f_distinct_masks_sum
SELECT c.region, SUM(o.amount) AS paid_amount_by_region FROM orders o JOIN customers c ON c.customer_id = o.customer_id WHERE EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.order_id) GROUP BY c.region
