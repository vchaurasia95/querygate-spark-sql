-- id: d_latest_event_no_order
-- split: wrong_dev
-- category: top_n_order
-- label: faulty
-- ordered: yes
-- fault: LIMIT 1 without ORDER BY returns an arbitrary event, not the latest.
-- evidence: alias latest_event_id + LIMIT without ORDER BY
-- reference: reference/d_latest_event_no_order.sql
SELECT event_id AS latest_event_id FROM events LIMIT 1
