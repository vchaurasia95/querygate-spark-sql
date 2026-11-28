-- Toy schema for the wrong-answer benchmark (splits heldout3 and wrong_dev).
-- QueryGate sees only the SQL; any "intent" must be evident from the SQL itself.
-- Written from scratch for this benchmark; no real data. All timestamps are UTC
-- (the harness sets spark.sql.session.timeZone=UTC before loading).
--
-- Deliberate features so that common bugs change results:
--   customers 4 and 5 have no orders; customer 3 has a NULL tier, customer 5 a NULL region
--   order 108 is a guest checkout (NULL customer_id); order 107 has a NULL amount
--   orders 101 / 102 sit on either side of midnight 2025-06-30 / 2025-07-01;
--   order 104 is late on 2025-07-31; order 105 is exactly 2025-08-01 00:00:00
--   order 101 has two order_items rows and order 102 has two payments (fan-out)
--   orders 102 and 105 have the same amount (50.0)
--   payment 6 is an unmatched gift-card payment (NULL order_id)
--   event 1 has counter = INT max; event tags arrays have 0 to 3 elements;
--   event 5 has score_den = 0

CREATE OR REPLACE TEMP VIEW customers AS
SELECT * FROM VALUES
  (1, 'Alice', 'EU',   'gold',   TIMESTAMP '2025-01-05 10:00:00'),
  (2, 'Bob',   'US',   'silver', TIMESTAMP '2025-02-10 09:00:00'),
  (3, 'Carol', 'EU',   CAST(NULL AS STRING), TIMESTAMP '2025-03-01 00:00:00'),
  (4, 'Dan',   'US',   'gold',   TIMESTAMP '2025-04-01 12:00:00'),
  (5, 'Eve',   CAST(NULL AS STRING), 'silver', TIMESTAMP '2025-05-20 08:00:00'),
  (6, 'Frank', 'APAC', 'gold',   TIMESTAMP '2025-06-15 18:00:00')
AS t(customer_id, name, region, tier, signup_ts);

CREATE OR REPLACE TEMP VIEW orders AS
SELECT * FROM VALUES
  (101, 1, TIMESTAMP '2025-06-30 23:59:59', 'shipped',   CAST(100.0 AS DOUBLE), CAST(NULL AS STRING)),
  (102, 1, TIMESTAMP '2025-07-01 00:00:00', 'shipped',   CAST(50.0 AS DOUBLE),  'SUMMER'),
  (103, 2, TIMESTAMP '2025-07-15 12:00:00', 'cancelled', CAST(80.0 AS DOUBLE),  CAST(NULL AS STRING)),
  (104, 2, TIMESTAMP '2025-07-31 23:30:00', 'shipped',   CAST(30.0 AS DOUBLE),  CAST(NULL AS STRING)),
  (105, 3, TIMESTAMP '2025-08-01 00:00:00', 'shipped',   CAST(50.0 AS DOUBLE),  'SUMMER'),
  (106, 6, TIMESTAMP '2025-07-20 09:00:00', 'returned',  CAST(40.0 AS DOUBLE),  CAST(NULL AS STRING)),
  (107, 3, TIMESTAMP '2025-07-10 10:00:00', 'pending',   CAST(NULL AS DOUBLE),  CAST(NULL AS STRING)),
  (108, CAST(NULL AS INT), TIMESTAMP '2025-07-05 14:00:00', 'shipped', CAST(25.0 AS DOUBLE), CAST(NULL AS STRING))
AS t(order_id, customer_id, order_ts, status, amount, coupon);

CREATE OR REPLACE TEMP VIEW products AS
SELECT * FROM VALUES
  (1, 'Widget',    'tools', CAST(60.0 AS DOUBLE)),
  (2, 'Gizmo',     'toys',  CAST(20.0 AS DOUBLE)),
  (3, 'Doohickey', 'tools', CAST(25.0 AS DOUBLE))
AS t(product_id, name, category, list_price);

CREATE OR REPLACE TEMP VIEW order_items AS
SELECT * FROM VALUES
  (1, 101, 1, 1, CAST(60.0 AS DOUBLE)),
  (2, 101, 2, 2, CAST(20.0 AS DOUBLE)),
  (3, 102, 1, 1, CAST(50.0 AS DOUBLE)),
  (4, 103, 3, 4, CAST(20.0 AS DOUBLE)),
  (5, 104, 2, 1, CAST(30.0 AS DOUBLE)),
  (6, 105, 3, 2, CAST(25.0 AS DOUBLE)),
  (7, 108, 2, 1, CAST(25.0 AS DOUBLE))
AS t(item_id, order_id, product_id, qty, unit_price);

CREATE OR REPLACE TEMP VIEW payments AS
SELECT * FROM VALUES
  (1, 101, 'card',    CAST(100.0 AS DOUBLE), TIMESTAMP '2025-07-01 00:05:00'),
  (2, 102, 'card',    CAST(30.0 AS DOUBLE),  TIMESTAMP '2025-07-01 00:10:00'),
  (3, 102, 'voucher', CAST(20.0 AS DOUBLE),  TIMESTAMP '2025-07-01 00:10:00'),
  (4, 103, 'card',    CAST(80.0 AS DOUBLE),  TIMESTAMP '2025-07-15 12:05:00'),
  (5, 105, 'paypal',  CAST(50.0 AS DOUBLE),  TIMESTAMP '2025-08-01 00:02:00'),
  (6, CAST(NULL AS INT), 'giftcard', CAST(15.0 AS DOUBLE), TIMESTAMP '2025-07-20 10:00:00')
AS t(payment_id, order_id, method, paid, paid_ts);

CREATE OR REPLACE TEMP VIEW events AS
SELECT * FROM VALUES
  (1, 1, TIMESTAMP '2025-07-01 00:00:00', 'login',    array('a', 'b'),      2147483647, 7, 2),
  (2, 1, TIMESTAMP '2025-07-01 23:59:59', 'purchase', array('a'),           5,          1, 3),
  (3, 2, TIMESTAMP '2025-07-02 08:00:00', 'login',    array('x', 'y', 'z'), 3,          9, 4),
  (4, 3, TIMESTAMP '2025-07-02 00:00:00', 'login',    CAST(array() AS ARRAY<STRING>), 0, 0, 1),
  (5, 6, TIMESTAMP '2025-07-03 12:00:00', 'logout',   array('q'),           CAST(NULL AS INT), 5, 0)
AS t(event_id, customer_id, event_ts, kind, tags, counter, score_num, score_den);
