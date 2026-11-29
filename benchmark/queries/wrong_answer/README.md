# Wrong-answer splits: heldout3 and wrong_dev

Queries that Spark parses, plans and (mostly) runs without complaint, but that
return the wrong answer for what the SQL itself says it computes. QueryGate
sees only the SQL, so every bug must be visible from the SQL text: column
aliases and CTE names (`orders_without_coupon`, `top_2_orders_by_amount`,
`overall_avg_order_amount`), table and column names, and query structure.
No external description of intent is used.

- `heldout3/`: 60 queries (36 faulty, 24 correct controls). Frozen before any
  v0.4 prompt or rule change, and never used for tuning.
- `dev/` (split `wrong_dev`): 10 queries with different scenarios. Only these,
  and the earlier dev splits, may be used to tune prompts or rules.
- `data/schema.sql`: the toy tables (customers, orders, products, order_items,
  payments, events). The rows are hand-crafted so that each bug changes the
  result: NULL keys and values, fan-out, midnight and end-of-day timestamps,
  customers without orders, equal amounts, INT max, and short arrays.

## Header fields

| field | meaning |
|---|---|
| id, split, category | identity and bug category |
| label | `faulty` or `correct`. Verified against Spark, see below |
| ordered | `yes` if row order is part of the answer (top-N queries) |
| fault | for faulty queries: what is wrong |
| evidence | what in the SQL text makes the bug (or the correctness) visible |
| reference | path to a reference query that computes what the SQL evidently means |

## Ground truth

`harness/wrong_answer_truth.py` loads the data into Spark 4.0.1 (local[1], UTC)
and runs each query and its reference with ANSI on and off. A query is faulty
when its result differs from the reference, when it errors, or when it uses
LIMIT without ORDER BY (the result is not guaranteed). It is correct when the
results are identical. All 70 header labels match the measured outcome with ANSI
on. The EXPLAIN check excludes the optimizer rule `ConvertToLocalRelation`, so
the inline toy tables are planned like stored tables instead of being evaluated
at planning time.
