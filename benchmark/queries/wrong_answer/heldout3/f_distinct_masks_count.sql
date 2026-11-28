-- id: f_distinct_masks_count
-- split: heldout3
-- category: distinct_masking
-- label: faulty
-- ordered: no
-- fault: COUNT(DISTINCT o.amount) counts distinct amounts, not paid orders.
-- evidence: alias paid_order_count over COUNT(DISTINCT amount) after a fan-out join
-- reference: reference/f_distinct_masks_count.sql
SELECT COUNT(DISTINCT o.amount) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id
