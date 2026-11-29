-- reference for f_distinct_masks_count
SELECT COUNT(DISTINCT o.order_id) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id
