-- id: sha2_257
-- split: dev
-- category: function_args
-- label: valid
-- intended_fault: none (unsupported bit length returns NULL)
-- fault_token: sha2|257
-- expected_ansi_on: OK
-- expected_ansi_off: OK
-- notes: near-miss: v0.1 prompt labeled it faulty
SELECT sha2('Spark', 257)
