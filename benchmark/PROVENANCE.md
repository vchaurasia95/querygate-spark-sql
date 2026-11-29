# Provenance

## Clean-room statement

Every query in this benchmark was written from scratch for this project,
against a small public toy schema defined in `harness/spark_truth.py`:

| table     | columns |
|-----------|---------|
| users     | id INT, name STRING, age INT, user_id INT |
| orders    | id INT, order_id INT, customer_id INT, amount DOUBLE |
| customers | customer_id INT, name STRING |
| prod      | id INT, name STRING, price DOUBLE |
| events    | event_id INT, user_id INT, ts_str STRING, payload STRING, amount_str STRING, tags STRING, created_at TIMESTAMP |
| payments  | pay_id INT, note STRING, amount_str STRING, total DOUBLE, divisor INT, qty INT, items ARRAY<INT>, pos INT, created_str STRING, created_ts TIMESTAMP |

No query, schema, log, error message or other material from any employer,
client or proprietary system was used. The queries exercise documented,
public Spark SQL behavior (Apache Spark 4.0.1).

## Splits

- **dev** (30 queries): the queries from the v0.1 pilot. These were used,
  together with Spark's actual behavior, to correct the model validator
  prompt for v0.2, so v0.2 scores on dev are optimistic.
- **heldout** (30 queries): written after the v0.2 prompt was frozen and
  committed before any v0.2 run (see the git history of
  `benchmark/queries/`). They were not used to tune the prompt and do not
  reuse examples from the prompt. After v0.2 was scored on them, they were
  folded into the development set for v0.3.
- **heldout2** (40 queries): written for v0.3 and committed as the first
  commit on branch `v0.3-runtime`, before any v0.3 rule or prompt code
  existed. Not drawn from the prompts or the earlier splits. Faulty queries
  carry a `failure_kind` header: `deterministic` (the failure is certain
  from the SQL text) or `data_dependent` (it depends on the data; the
  one-row `payments` table is built to trigger it, and Spark was run to
  confirm that it does).
- **heldout3** (60 queries) and **wrong_dev** (10): wrong-answer queries
  (`queries/wrong_answer/`) with their own toy schema
  (`queries/wrong_answer/data/schema.sql`). Written from scratch. Frozen in a
  commit made before any v0.4 prompt or rule change. Only wrong_dev may be used
  for tuning. Labels are measured by comparing each query with a reference query
  on Spark (`harness/wrong_answer_truth.py`).

## Labels

The `label` header is the author's expectation, written before running
Spark. The benchmark scores against Spark's **measured** outcome with
`spark.sql.ansi.enabled=true` (see `results/spark-4.0.1/`). Any query whose
measured outcome disagrees with its header label is listed in the report.
