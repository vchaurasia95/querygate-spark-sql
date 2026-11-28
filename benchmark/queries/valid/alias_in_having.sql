-- id: alias_in_having
-- split: dev
-- category: alias_resolution
-- label: valid
-- intended_fault: none (v0.1 prompt claimed alias not allowed in HAVING)
-- fault_token: order_count
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: near-miss: v0.1 prompt labeled it faulty
SELECT customer_id, COUNT(*) AS order_count FROM orders GROUP BY customer_id HAVING order_count > 5
