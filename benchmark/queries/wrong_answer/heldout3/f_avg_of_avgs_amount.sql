-- id: f_avg_of_avgs_amount
-- split: heldout3
-- category: avg_of_averages
-- label: faulty
-- ordered: no
-- fault: Averages per-customer averages, weighting customers equally instead of orders.
-- evidence: alias overall_avg_order_amount over AVG of per-group AVG
-- reference: reference/f_avg_of_avgs_amount.sql
SELECT AVG(avg_amount) AS overall_avg_order_amount FROM (SELECT customer_id, AVG(amount) AS avg_amount FROM orders GROUP BY customer_id) t
