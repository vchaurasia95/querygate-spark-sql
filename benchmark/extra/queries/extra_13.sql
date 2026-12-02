-- id: extra_13
-- split: extra1
-- category: bad_regex
-- label: faulty
-- expected_ansi_on: RUNTIME_FAIL
-- fault: unclosed character class in regexp_replace
-- notes: Original draft had no FROM; FROM customers added.
SELECT regexp_replace(name, '[a-z', 'x') FROM customers
