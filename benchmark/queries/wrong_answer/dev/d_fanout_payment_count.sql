-- id: d_fanout_payment_count
-- split: wrong_dev
-- category: fan_out
-- label: faulty
-- ordered: no
-- fault: COUNT(*) after joining payments counts payments, not orders.
-- evidence: alias paid_order_count over COUNT(*) after a fan-out join
-- reference: reference/d_fanout_payment_count.sql
SELECT o.customer_id, COUNT(*) AS paid_order_count FROM orders o JOIN payments p ON p.order_id = o.order_id GROUP BY o.customer_id
