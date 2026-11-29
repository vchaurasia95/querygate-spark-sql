# sqlsure rulebooks for the toy schemas

[sqlsure](https://github.com/sqlsure/sqlsure) (Apache-2.0) checks SQL against
declared facts, not data: each table's **grain** (its primary key), declared
**joins** (cardinality + keys) and the **additivity** of measures. With no
declaration it reports "can't verify" (UNDECLARED_JOIN) rather than approving.

These rulebooks are deliberately **minimal**: only what a team would plausibly
declare for these toy tables. That is primary keys as grain, foreign keys as
many-to-one joins, and money and quantity columns as additive, unit prices as
non-additive. They were written and committed before any baseline run.

- `model_benchmark.json` covers the schema of dev, heldout and heldout2 (users,
  orders, customers, prod, events, payments; see `harness/spark_truth.py`).
- `model_wrong_answer.json` covers heldout3 and wrong_dev (customers, orders,
  products, order_items, payments, events; see
  `queries/wrong_answer/data/schema.sql`).

Facts declared:

| schema | grain | joins (many_to_one) | measures |
|---|---|---|---|
| benchmark | users.id, orders.order_id, customers.customer_id, prod.id, events.event_id, payments.pay_id | orders.customer_id → customers.customer_id; events.user_id → users.id | orders.amount, payments.total, payments.qty additive; prod.price non-additive |
| wrong_answer | customers.customer_id, orders.order_id, products.product_id, order_items.item_id, payments.payment_id, events.event_id | orders → customers (customer_id); order_items → orders (order_id); order_items → products (product_id); payments → orders (order_id); events → customers (customer_id) | orders.amount, order_items.qty, payments.paid additive; order_items.unit_price, products.list_price non-additive |

Not declared (on purpose, to keep the rulebook minimal): self-joins, the
customers-by-region relationship, events.counter, score_num / score_den, and every
column of the benchmark schema not listed above.
