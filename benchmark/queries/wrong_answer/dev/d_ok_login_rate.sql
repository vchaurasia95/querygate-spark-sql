-- id: d_ok_login_rate
-- split: wrong_dev
-- category: integer_division
-- label: correct
-- ordered: no
-- fault: none
-- evidence: fractional division for a rate
-- reference: reference/d_ok_login_rate.sql
SELECT count_if(kind = 'login') / COUNT(*) AS login_rate FROM events
