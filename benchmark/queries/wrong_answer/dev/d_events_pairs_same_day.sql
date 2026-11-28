-- id: d_events_pairs_same_day
-- split: wrong_dev
-- category: self_join_pairs
-- label: faulty
-- ordered: no
-- fault: Self-join without an inequality pairs each event with itself.
-- evidence: alias event_pairs_same_day + self-join with only an equality predicate
-- reference: reference/d_events_pairs_same_day.sql
SELECT a.event_id AS event_a, b.event_id AS event_b FROM events a JOIN events b ON to_date(a.event_ts) = to_date(b.event_ts)
