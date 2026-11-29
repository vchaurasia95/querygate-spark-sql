-- id: c_exists_paid_total
-- split: heldout3
-- category: fan_out
-- label: correct
-- ordered: no
-- fault: none
-- evidence: EXISTS instead of a fan-out join
-- reference: reference/c_exists_paid_total.sql
SELECT SUM(o.amount) AS paid_orders_total_amount FROM orders o WHERE EXISTS (SELECT 1 FROM payments p WHERE p.order_id = o.order_id)
