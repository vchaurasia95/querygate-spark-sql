-- id: struct_unnamed
-- split: dev
-- category: function_args
-- label: valid
-- intended_fault: none (fields auto-named col1..col3)
-- fault_token: struct
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: near-miss: v0.1 prompt labeled it faulty
SELECT STRUCT(1, 'a', 'extra') AS s
