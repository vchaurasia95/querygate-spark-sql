-- id: extra_07
-- split: extra1
-- category: window_filter
-- label: correct
-- expected_ansi_on: OK
-- fault: none: ROW_NUMBER filtered in an outer query is the correct pattern
-- notes: Labelled as a bug in the original draft; corrected.
SELECT *
FROM (
  SELECT *, ROW_NUMBER() OVER (PARTITION BY user_id ORDER BY ts) AS rn
  FROM events
) t
WHERE rn = 1
