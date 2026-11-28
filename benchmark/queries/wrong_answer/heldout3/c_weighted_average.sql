-- id: c_weighted_average
-- split: heldout3
-- category: avg_of_averages
-- label: correct
-- ordered: no
-- fault: none
-- evidence: overall average computed from totals, not averages of averages
-- reference: reference/c_weighted_average.sql
SELECT SUM(total_amount) / SUM(n_amounts) AS overall_avg_order_amount FROM (SELECT customer_id, SUM(amount) AS total_amount, COUNT(amount) AS n_amounts FROM orders GROUP BY customer_id) t
