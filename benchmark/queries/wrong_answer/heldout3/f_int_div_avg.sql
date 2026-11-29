-- id: f_int_div_avg
-- split: heldout3
-- category: integer_division
-- label: faulty
-- ordered: no
-- fault: SUM(qty) DIV COUNT(*) truncates the average to an integer.
-- evidence: alias avg_qty_per_line computed with integer division (DIV)
-- reference: reference/f_int_div_avg.sql
SELECT SUM(qty) DIV COUNT(*) AS avg_qty_per_line FROM order_items
