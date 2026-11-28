-- id: h2_create_missing_comma
-- split: heldout2
-- category: ddl
-- label: faulty
-- failure_kind: deterministic
-- intended_fault: missing comma between column definitions
-- fault_token: comma|name
-- expected_ansi_on: PARSE_FAIL
-- expected_ansi_off: PARSE_FAIL
CREATE TABLE t2 (id INT name STRING) USING parquet
