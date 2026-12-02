# Extra query set: extra1

19 short Spark SQL queries contributed after 0.6.0 to stress common footguns: silent wrong answers, runtime
failures, and correct queries that a checker might over-flag. Reported on its own.

**Not part of the frozen benchmark.** These queries are not in `benchmark/queries/`, are not read by
`harness/*.py`, and do not change any number in `benchmark/results/report.md`. They were written after 0.6.0 was
released, not frozen before the rules or prompt, and several are textbook patterns close to examples in the README
(the LEFT JOIN + WHERE and fan-out cases). Treat the results as a sanity check, not a held-out score.

## Layout

```
extra/
  queries/extra_NN.sql      one query each, with -- key: value headers
  run_extra.py              Spark ground truth and QueryGate runs
  results/spark-4.0.1.json  Spark 4.0.1, ANSI on and off: EXPLAIN, outcome, rows, reference rows
  results/rules.json        QueryGate 0.6.0, rules mode, 1 run (deterministic)
  results/rules-llm.json    QueryGate 0.6.0, rules + gemini/gemini-2.5-flash, 3 runs
  results/report.md         per-query table and summary
```

## Labels

Headers: `id`, `split` (`extra1`), `category`, `label`, `expected_ansi_on`, `fault`, `notes`.

| label | meaning | queries |
|---|---|---|
| `faulty` | wrong answer or a Spark error | 01, 02, 03, 05, 06, 08, 11, 12, 13, 14, 15 |
| `warning` | not wrong, but non-deterministic; a warning is the expected verdict | 04 |
| `correct` | Spark runs it and it computes what it says | 07, 10, 16, 17, 18, 19 |
| `duplicate` | same pattern as another query; excluded from counts | 09 (of 01) |

The original draft of this set had several wrong labels, fixed before any run: 07, 10 and 16 are correct
(not bugs); 06 and 15 fail Spark analysis (plain errors, not silent bugs); 09 duplicates 01; 13 had no FROM and now
reads `FROM customers`; 12 is labelled for ANSI on (Spark 4's default), where it throws; 04 expects a warning.

## Ground truth

`run_extra.py truth` runs each query on local Spark 4.0.1 with ANSI on and off over small parquet-backed tables
(`TABLES` in the script). The rows are chosen so each bug changes the result: a customer without orders, an order
with a NULL `customer_id`, an order with three items, a soft-deleted user and a sale with quantity 0. For the
silent-bug queries it also runs a reference query (`REFERENCES`) and records whether the answers differ. Every
`faulty` silent-bug query (01, 02, 03, 05, 08) returns a different answer from its reference.

11 and 12 have no FROM, so Spark constant-folds them during planning and EXPLAIN already fails. 13 and 14 pass
EXPLAIN and fail only when run.

## Running

```bash
python benchmark/extra/run_extra.py truth --out benchmark/extra/results/spark-4.0.1.json
python benchmark/extra/run_extra.py querygate --mode rules --runs 1 --out benchmark/extra/results/rules.json
python benchmark/extra/run_extra.py querygate --mode llm --runs 3 --out benchmark/extra/results/rules-llm.json
```

LLM mode needs `pip install "querygate-spark[llm]"` and a provider key in the repo's `.env`.
