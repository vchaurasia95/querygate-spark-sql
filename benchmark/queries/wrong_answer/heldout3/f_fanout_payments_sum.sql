-- id: f_fanout_payments_sum
-- split: heldout3
-- category: fan_out
-- label: faulty
-- ordered: no
-- fault: Joining payments repeats order 102 (two payments), so SUM(o.amount) counts it twice.
-- evidence: SUM of an order-level column after joining payments; alias paid_orders_total_amount
-- reference: reference/f_fanout_payments_sum.sql
SELECT SUM(o.amount) AS paid_orders_total_amount FROM orders o JOIN payments p ON p.order_id = o.order_id
