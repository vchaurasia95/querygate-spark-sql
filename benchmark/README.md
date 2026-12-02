# QueryGate Spark SQL benchmark

Measures whether QueryGate catches Spark SQL errors **before compute** and how
clear its messages are compared with Spark's native errors.

## Layout

```
benchmark/
  queries/
    valid/<id>.sql                 queries Spark 4.0.1 accepts (incl. near-misses)
    faulty/<category>/<id>.sql     queries Spark rejects with ANSI on
  harness/
    common.py                      query loader, scoring helpers
    spark_truth.py                 Spark ground truth (ANSI on and off)
    run_gatekeeper.py              runs QueryGate N times per query (--impl pkg = querygate_spark)
    gatekeeper_v01.py              v0.1 pipeline (tag v0.1-baseline) with the intended config
    summarize.py                   scores, CSV, message-quality proxies, blind pairs
  results/<run>/                   jsonl, csv, environment.json, message_pairs.md, report.md
  extra/                           extra1: 19 contributed queries, reported on their own (not a frozen split)
  LICENSE-DATA                     CC BY 4.0 for queries and results
  PROVENANCE.md                    clean-room statement, splits, labels
```

## Query file format

Each `.sql` file holds one query preceded by `-- key: value` header lines:

| field | meaning |
|---|---|
| id | unique query id (file name) |
| split | `dev` (pilot queries), `heldout` (v0.2 held-out; part of the dev set since v0.3) or `heldout2` (v0.3 held-out, never used for tuning) |
| category | fault category, or `valid_control` / `near_miss_valid` |
| label | `faulty` or `valid`: the author's expectation for Spark with ANSI on |
| failure_kind | faulty only (heldout2): `deterministic` or `data_dependent` |
| intended_fault | what is wrong, in words (or `none`) |
| fault_token | `|`-separated tokens that a good error message should mention (case-insensitive) |
| expected_ansi_on / expected_ansi_off | expected Spark outcome: `PARSE_FAIL`, `ANALYSIS_FAIL`, `RUNTIME_FAIL` or `OK` |
| notes | optional |

## Ground truth

`harness/spark_truth.py` runs every query on a local Spark 4.0.1 session
(`local[1]`, UI off, temp views over one-row in-memory DataFrames) twice:
with `spark.sql.ansi.enabled` true and false. For each run it records:

- **parse**: `sessionState.sqlParser.parsePlan`
- **explain**: analysis + `queryExecution.optimizedPlan` + `executedPlan`, i.e.
  everything Spark does before compute (constant folding included)
- **execute**: `collect()`
- **outcome**: the first failing stage (`PARSE_FAIL`, `ANALYSIS_FAIL`,
  `RUNTIME_FAIL`) or `OK`, plus Spark's full native error message.

DDL (`ALTER TABLE`) is not executed against the temp views; only parse is
used for its outcome.

## Scoring

A query is **faulty** if Spark's measured ANSI-on outcome is not `OK`.

- **catch**: QueryGate's majority verdict is `isValidSQL=false` on a faulty query
- **miss**: majority verdict `true` on a faulty query
- **false alarm**: majority verdict `false` on a query Spark runs OK with ANSI on
- **flip**: the verdicts differ across the runs of one query
- **crash / output error**: no parseable JSON verdict
- **catch gap**: faulty queries that pass `explain` (so only fail at compute
  time), i.e. where a validator adds value over Spark's own planner

## Running

```powershell
python benchmark/harness/spark_truth.py --out benchmark/results/spark-4.0.1
python benchmark/harness/run_gatekeeper.py --impl pkg --split all --runs 3 --out benchmark/results/current
# older versions run from a git worktree of their tag, e.g.:
# python benchmark/harness/run_gatekeeper.py --impl v0.3 --code-dir ../v03-worktree --split heldout3 --runs 3 --out ...
python benchmark/harness/summarize.py
```

Needs Java 17+, `pyspark==4.0.1`, `pip install -e ".[llm]"` (see requirements.txt), and `GOOGLE_API_KEY`
in the repo's `.env` (never committed).
