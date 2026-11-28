-- id: add_column_singular
-- split: dev
-- category: ddl
-- label: valid
-- intended_fault: none (singular ADD COLUMN is accepted)
-- fault_token: add column
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: execution skipped: prod is a temp view in the harness
ALTER TABLE prod ADD COLUMN price2 DECIMAL(10,2)
