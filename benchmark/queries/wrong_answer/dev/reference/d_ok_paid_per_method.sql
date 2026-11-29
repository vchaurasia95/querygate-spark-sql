-- reference for d_ok_paid_per_method
SELECT p.method, SUM(p.paid) AS total_paid FROM payments p GROUP BY p.method
