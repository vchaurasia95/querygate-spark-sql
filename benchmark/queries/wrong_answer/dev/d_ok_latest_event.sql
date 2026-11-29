-- id: d_ok_latest_event
-- split: wrong_dev
-- category: top_n_order
-- label: correct
-- ordered: yes
-- fault: none
-- evidence: ORDER BY ... DESC + LIMIT
-- reference: reference/d_ok_latest_event.sql
SELECT event_id AS latest_event_id FROM events ORDER BY event_ts DESC LIMIT 1
