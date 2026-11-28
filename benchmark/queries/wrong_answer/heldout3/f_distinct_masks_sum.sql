-- id: f_distinct_masks_sum
-- split: heldout3
-- category: distinct_masking
-- label: faulty
-- ordered: no
-- fault: SUM(DISTINCT o.amount) hides the payment fan-out but also merges different orders with equal amounts.
-- evidence: SUM(DISTINCT amount) after a fan-out join; alias paid_amount_by_region
-- reference: reference/f_distinct_masks_sum.sql
SELECT c.region, SUM(DISTINCT o.amount) AS paid_amount_by_region FROM orders o JOIN payments p ON p.order_id = o.order_id JOIN customers c ON c.customer_id = o.customer_id GROUP BY c.region
