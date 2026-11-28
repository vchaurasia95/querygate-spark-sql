-- id: and_ampamp
-- split: dev
-- category: grammar
-- label: faulty
-- intended_fault: && is not a Spark operator
-- fault_token: &&
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
SELECT TRUE && FALSE
