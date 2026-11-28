-- id: f_avg_of_avgs_qty
-- split: heldout3
-- category: avg_of_averages
-- label: faulty
-- ordered: no
-- fault: Averages per-order averages, weighting orders equally instead of order lines.
-- evidence: alias avg_qty_per_line over AVG of per-order AVG
-- reference: reference/f_avg_of_avgs_qty.sql
SELECT AVG(avg_qty) AS avg_qty_per_line FROM (SELECT order_id, AVG(qty) AS avg_qty FROM order_items GROUP BY order_id) t
