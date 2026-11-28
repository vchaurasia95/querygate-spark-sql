-- id: ambig_on
-- split: dev
-- category: join_ambiguity
-- label: faulty
-- intended_fault: unqualified id in ON is ambiguous
-- fault_token: id
-- expected_ansi_on: ANALYSIS_FAIL
-- expected_ansi_off: ANALYSIS_FAIL
SELECT t1.id, t2.name FROM users t1 JOIN orders t2 ON id = t1.id
