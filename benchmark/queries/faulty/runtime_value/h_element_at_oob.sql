-- id: h_element_at_oob
-- split: heldout
-- category: runtime_value
-- label: faulty
-- intended_fault: index 5 is past the end of a 2-element array
-- fault_token: element_at|5
-- expected_ansi_on: RUNTIME_FAIL
-- expected_ansi_off: OK
-- notes: ANSI-off silent NULL
SELECT element_at(split(tags, ','), 5) AS t FROM events
