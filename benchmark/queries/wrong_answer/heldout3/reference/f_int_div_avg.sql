-- reference for f_int_div_avg
SELECT SUM(qty) / COUNT(*) AS avg_qty_per_line FROM order_items
