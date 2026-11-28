-- id: h_div_zero_col
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: divisor id - 1 is zero for id = 1
-- fault_token: /|zero|id - 1
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: ANSI-off silent NULL
SELECT order_id, amount / (id - 1) AS ratio FROM orders
