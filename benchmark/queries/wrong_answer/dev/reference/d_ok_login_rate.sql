-- reference for d_ok_login_rate
SELECT AVG(CASE WHEN kind = 'login' THEN 1.0 ELSE 0.0 END) AS login_rate FROM events
