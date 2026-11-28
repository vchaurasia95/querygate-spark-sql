-- id: h_order_before_group
-- split: heldout
-- category: grammar
-- label: faulty
-- intended_fault: ORDER BY placed before GROUP BY
-- fault_token: order by|group by
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT customer_id, SUM(amount) FROM orders ORDER BY customer_id GROUP BY customer_id
