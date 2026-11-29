-- id: f_between_single_day
-- split: heldout3
-- category: date_range
-- label: faulty
-- ordered: no
-- fault: BETWEEN '2025-07-01' AND '2025-07-01' on a timestamp only matches exactly midnight.
-- evidence: alias events_on_2025_07_01 + BETWEEN on a timestamp with equal date-only bounds
-- reference: reference/f_between_single_day.sql
SELECT COUNT(*) AS events_on_2025_07_01 FROM events WHERE event_ts BETWEEN '2025-07-01' AND '2025-07-01'
