# QueryGate for Spark SQL

[![tests](https://github.com/vchaurasia95/querygate-spark-sql/actions/workflows/tests.yml/badge.svg?branch=master)](https://github.com/vchaurasia95/querygate-spark-sql/actions/workflows/tests.yml)
[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24633580.svg)](https://doi.org/10.5281/zenodo.24633580)

**Spark `EXPLAIN` accepts all 36 wrong-answer bugs in our benchmark.** QueryGate's deterministic rules flag 12 of them
in about 1 ms with no API key. With the optional LLM reviewer it flags 33 (32 in the 0.6 re-run). Across 68 correct
queries it never returned *invalid*, while a plain LLM prompt catches as many bugs but called 5 correct queries
invalid. Details in the benchmark table below.

Check Spark SQL **before it runs**. QueryGate combines three layers:

1. **Parser**: SQLGlot (Spark dialect) catches grammar errors.
2. **Deterministic rules**: no schema, no network, about 1 ms. They catch errors that only show up at runtime
   (invalid regex and datetime patterns, literal value errors, `element_at(..., 0)`), window functions in
   WHERE, missing GROUP BY, and text-certain wrong-answer hazards (`= NULL`, comma joins without a predicate,
   LIMIT without ORDER BY, a LEFT JOIN undone by a WHERE filter, NOT IN over a nullable subquery). They warn
   about runtime risks (casts and divisions that may fail under ANSI or silently return NULL).
3. **Optional LLM reviewer**, through [LiteLLM](https://docs.litellm.ai/) (any provider): explains errors in
   plain language and flags likely wrong-answer bugs. A certain rule finding skips the LLM call.

Each query gets a verdict: **valid**, **warning** (it runs, but may fail or return a misleading result) or
**invalid**. Every finding says which part of the query is wrong and why. On bugs that pass Spark `EXPLAIN`, the
reason was hand-checked: 11 of 12 runtime-only faults named correctly by the rules alone, and 33 of 33 wrong-answer
catches with the LLM. Syntax errors get a plain-language explanation in LLM mode (see
"Plain-language errors" below).

![querygate check catching a LEFT JOIN undone by WHERE and a NOT IN over a nullable subquery](https://raw.githubusercontent.com/vchaurasia95/querygate-spark-sql/master/demo/querygate-demo.gif)

## Benchmark at a glance

Scored against Apache Spark 4.0.1 ground truth on frozen query sets (full method, per-query results and caveats in
[`benchmark/results/report.md`](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/benchmark/results/report.md)).
The LLM layer used gemini-2.5-flash; "plain LLM prompt" is the same model with a short generic prompt.

| System | Runtime and compile errors caught (heldout2, 24 faulty) | Silent wrong answers caught for the right reason (heldout3, 36 faulty) | False alarms on correct queries (68, all splits) | Warnings on correct queries (68, all splits) | Median latency (heldout3) | Network or API key |
|---|---|---|---|---|---|---|
| **QueryGate, rules only** | 18 | 12 | **0** | 5 | **0.6 ms** | no |
| **QueryGate, rules + LLM (v0.4 prompt)** | 21 | **33** | **0** | 5 | 3.2 s | yes |
| Plain LLM prompt | 22 | **33** | 5 | 9 | 3.0 s | yes |
| Spark `EXPLAIN` | 12 | 0 | 1 | 0 | needs Spark | no |
| SQLFluff (all rules) | 14 | 5 | 0 | 51 | 20 ms | no |
| sqlsure | 0 | 4 | 2 | 1 | 0.3 ms | no |

- **Runtime-only faults:** 12 heldout2 queries pass Spark `EXPLAIN` and only fail during compute. The rules flag 11
  of them, for the right reason, in under a millisecond and with no network. The plain LLM prompt also flags 11, but
  names the right reason for 9.
- **No false alarms:** QueryGate never called a correct query invalid on any split; the plain LLM prompt did 5 times.
  On heldout3 the plain LLM prompt changed its verdict between runs on 5 queries, QueryGate on 1.
- **Read with care:** QueryGate rules + LLM on dev, heldout and heldout2 is one run (three runs on heldout3). The
  dev split was used for tuning, and heldout2 was written by the rule author before the rules existed. See the
  report's Caveats section.

## Install

```bash
pip install querygate-spark          # parser + rules only (no network, no API key)
pip install "querygate-spark[llm]"   # adds the LLM reviewer (LiteLLM)
```

Python 3.10+.

**LLM mode needs the `[llm]` extra.** The plain `pip install querygate-spark` does not include LiteLLM, so even
with an API key set, `--mode auto` stays rules-only and `--mode llm` / `validate(sql, mode="llm")` returns
`error` ("litellm is not installed"). Install `querygate-spark[llm]` (or `pip install litellm`) to use the LLM
reviewer.

## Quickstart

### Try it without installing

Needs [pipx](https://pipx.pypa.io) (or use `uvx --from querygate-spark querygate ...` with
[uv](https://docs.astral.sh/uv/)). No API key: rules only.

```bash
echo "SELECT c.id, COUNT(o.id) AS paid_orders FROM customers c LEFT JOIN orders o ON o.customer_id = c.id WHERE o.status = 'paid' GROUP BY c.id" \
  | pipx run --spec querygate-spark querygate check --mode rules -
```

```text
<stdin>: WARNING  (stage: rules, mode: rules)
  - [rules] The WHERE condition on o.status removes the NULL rows that the LEFT JOIN adds for unmatched rows, so the LEFT JOIN acts like an INNER JOIN. Move the condition into the ON clause if unmatched rows should stay.
```

### pre-commit

Add this to `.pre-commit-config.yaml` to check every staged `.sql` file before it is committed:

```yaml
repos:
  - repo: https://github.com/vchaurasia95/querygate-spark-sql
    rev: v0.7.2
    hooks:
      - id: querygate
```

The hook runs `querygate check --mode rules`: offline, deterministic, no API key. A **warning** or **invalid**
verdict fails the commit. To add the LLM reviewer, set a model and key (environment or `.env`) and use:

```yaml
      - id: querygate
        args: [--mode, auto]
        additional_dependencies: [litellm]
```

### Command line

```bash
querygate check query.sql                 # one or more files
cat query.sql | querygate check -         # stdin
querygate check --mode rules query.sql    # offline, deterministic
querygate check --json query.sql          # machine-readable
querygate check --model openai/gpt-4o-mini query.sql
querygate check -v query.sql               # trace each stage on stderr (-vv: raw LLM response too)
```

Exit codes (the worst over all inputs): `0` valid, `1` warning, `2` invalid, `3` error. That makes it usable as a
CI or pre-commit gate.

```text
$ querygate check --mode rules q.sql
q.sql: INVALID  (stage: rules, mode: rules)
  - [rules] The SELECT list mixes aggregate functions with name, which is not aggregated, and the query has no
    GROUP BY. Spark needs every non-aggregated column to appear in GROUP BY.
```

### Plain-language errors

When a query does not parse, rules-only mode shows the parser's message. In LLM mode, the error interpreter
explains the same error in plain language. Real output for [`demo/unclosed_in.sql`](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/demo/unclosed_in.sql), with
Spark's own message for comparison:

```text
$ cat unclosed_in.sql
SELECT id, status FROM orders WHERE status IN ('paid', 'open' ORDER BY id

# Spark 4.0.1, spark.sql(...)
[PARSE_SYNTAX_ERROR] Syntax error at or near 'IN'. SQLSTATE: 42601 (line 1, pos 43)

$ querygate check --mode rules unclosed_in.sql
unclosed_in.sql: INVALID  (stage: parser, mode: rules)
  - [parser] Syntax error: Expecting ). Line 1, Col: 70.
  SELECT id, status FROM orders WHERE status IN ('paid', 'open' ORDER BY id

$ querygate check --mode llm unclosed_in.sql
unclosed_in.sql: INVALID  (stage: error_interpreter, mode: llm, model: gemini/gemini-2.5-flash)
  - [llm] The `IN` clause is missing a closing parenthesis. The SQL parser expected a closing parenthesis after the list of values, but found an `ORDER BY` clause instead.
```

The explanation comes from the LLM, so its wording can vary between runs (2 of 3 runs gave the text above; the
third said the same thing in other words). The verdict and exit code come from the parser and do not change.

### Python

```python
from querygate_spark import validate

sql = "SELECT total / divisor AS ratio FROM payments"
r = validate(sql)
r.verdict       # "warning"
r.messages      # [Message(source="rules", severity="warning", text="'/ divisor' fails under ANSI ...", ...)]
r.stage         # "rules", "parser", "model_validator" or "error_interpreter"
r.latency_ms    # {"parser": ..., "rules": ..., "total": ...}, plus "llm": ... only when the LLM was called
r.to_dict()

validate(sql, mode="rules")                          # never calls an LLM
validate(sql, model="anthropic/claude-sonnet-4-5")   # any LiteLLM model string
validate(sql, suggest=True)                          # also ask for a suggested fix (see below)
```

### Suggested fixes (opt-in)

QueryGate's job is to find the problem. A suggested fix is optional and **off by default**. Turn it on with
`--suggest`, `QUERYGATE_SUGGEST=1` or `validate(sql, suggest=True)`. When the LLM raises a warning, QueryGate then
makes **one more LLM call**, with a separate prompt that only writes fixes, and puts the answer in its own field
(`Message.suggestion`, `"suggestion"` in `--json`). The suggestion never changes the verdict, and the detection
prompt is the same with suggestions on or off.

QueryGate sees only the SQL text, not your schema or data, so a suggestion is **not verified**: check it before
you apply it. The CLI labels it that way. When the model is not confident of a safe fix, it leaves the suggestion
out. Rule findings are deterministic and keep their fix inside the message text.

```text
$ querygate check --mode llm --suggest fanout.sql
fanout.sql: WARNING  (stage: model_validator, mode: llm, model: gemini/gemini-2.5-flash)
  - [llm] SUM(o.amount) after joining order_items adds each order's amount once per item ...
    suggestion (unverified, check against your schema): If amount is stored once per order, sum it from orders ...
```

Changed in 0.6: 0.5.0 showed suggestions by default, from the same call that does detection. `--no-suggestions` now
turns suggestions off even when `QUERYGATE_SUGGEST` is set.

### Schema-aware checks (optional)

Some wrong answers can't be seen in the SQL text. `SUM(o.amount)` after `JOIN order_items i ON o.order_id = i.order_id`
is right if each order has one item and wrong (counted once per item) if it has several. Only the schema's keys
say which. Give QueryGate a schema once and four more checks run, with no LLM:

| Rule | Verdict | Catches |
|---|---|---|
| `join_fanout` | warning | SUM / AVG / COUNT(col) over rows that a join repeats: a joined table is not joined on one of its keys |
| `unknown_column` | invalid | A column the table does not have (Spark fails with UNRESOLVED_COLUMN) |
| `unknown_table` | warning | A table the schema does not describe (schemas are often partial) |
| `join_type_mismatch` | warning / invalid | A join compares columns of different types, e.g. a STRING id with a BIGINT id. Spark casts the string: with ANSI on (default in 4.0) a value that does not parse fails the query (CAST_INVALID_INPUT); with ANSI off it becomes NULL and the row silently drops out of the join. Invalid when Spark cannot compare the types at all (a number with a DATE, DATATYPE_MISMATCH). Types follow subqueries and CTEs |

You set the schema up once; QueryGate finds it on its own:

- **A file in the project:** `querygate-schema.sql` (CREATE TABLE statements; keys from `PRIMARY KEY` / `UNIQUE`) and/or
  `querygate-schema.json` / `.yaml` (`tables: {orders: {keys: [[order_id]]}}`, useful to add keys a DDL does not declare).
  Or point `QUERYGATE_SCHEMA` at one or more files.
- **A dbt project:** run QueryGate from the folder with `dbt_project.yml` and it reads `target/manifest.json` (written by
  `dbt compile`, `run` or `build`). Keys come from `unique` tests, dbt_utils `unique_combination_of_columns` tests and
  `primary_key` / `unique` constraints; columns from the documented ones. A `manifest.json` can also be passed with
  `--schema`.
- **Exported once from Spark:** `querygate schema export --database sales` (or `--table main.sales.orders`, repeatable)
  writes `querygate-schema.sql` from the catalog, with Unity Catalog keys. Commit it so CI has the schema without Spark,
  and add `PRIMARY KEY (...)` lines for tables whose keys are not declared in the catalog. Needs `pyspark` or
  `databricks-connect`; in Python, `querygate_spark.schema.export_schema(spark, databases=["sales"])`.
- **A running SparkSession** (notebooks, Databricks): QueryGate reads only the tables a query uses from the catalog, with
  Unity Catalog `PRIMARY KEY` / `UNIQUE` constraints as keys, and caches them.
- **Explicitly:** `querygate check --schema schema.sql q.sql`, or `validate(sql, schema="schema.sql")` (also a dict,
  CREATE TABLE text or a `Schema`); `--no-schema` / `schema=False` turns it off.

```sql
-- querygate-schema.sql
CREATE TABLE orders (order_id BIGINT, customer_id BIGINT, amount DECIMAL(10,2), PRIMARY KEY (order_id));
CREATE TABLE order_items (item_id BIGINT, order_id BIGINT, qty INT, PRIMARY KEY (item_id));
```

```text
$ querygate check --mode rules fanout.sql
fanout.sql: WARNING  (stage: rules, mode: rules)
  - [rules] SUM(o.amount) aggregates rows of orders, but the join to order_items does not fix its key
    (item_id), so each orders row can appear once per matching order_items row and is counted several times. ...
```

A table with no known key is never reported, so a missing key means a missed warning, not a false one. Row counts
(`COUNT(*)`, `SUM(CASE WHEN ... THEN 1 ELSE 0 END)`) and DISTINCT aggregates are not reported: counting joined rows is
usually intended. Keys also follow derived tables: a subquery or CTE with GROUP BY or DISTINCT is keyed by those
columns, and one filtered to the first row of each partition (`rn = 1` on `ROW_NUMBER() OVER (PARTITION BY user_id ...)`,
or `QUALIFY ROW_NUMBER() ... = 1`) is keyed by its PARTITION BY columns. `RANK()` and `DENSE_RANK()` are not, since
ties keep several rows at rank 1. The check is static: it says rows *can* repeat under the declared keys, not that they did today.
In LLM mode the model also gets the columns and keys of the tables the query reads, after the SQL (the detection
prompt is unchanged). When every table the query reads has a known key, the `join_fanout` rule decides fan-out on
its own: an LLM warning about fan-out or duplicated rows is dropped (`-v` shows it under `merge`), and other LLM
warnings are kept. On the benchmark the LLM flagged correct queries that already used DISTINCT or pre-aggregation,
while the rule did not. Without a schema nothing changes.

### Text-to-SQL agents (LangChain)

An LLM that writes Spark SQL can write a query that runs without errors and returns the wrong answer.
[`examples/langchain`](https://github.com/vchaurasia95/querygate-spark-sql/tree/master/examples/langchain) has a LangChain 1.x agent middleware that checks every query the model
writes before the SQL tool runs. When QueryGate rejects a query, the tool is not called. The model gets the reason
and rewrites the query.

```python
agent = create_agent(model, tools=[run_spark_sql],
                     middleware=[QueryGateMiddleware(block_on=("invalid", "warning"), mode="rules")])
```

`python examples/langchain/demo.py` runs it with no API key, on a local SparkSession if pyspark is installed.

## Configuration

Keyword arguments to `validate()` and CLI flags override environment variables.

| Environment variable | CLI flag | Meaning |
|---|---|---|
| `QUERYGATE_MODEL` | `--model` | LiteLLM model string. Default `gemini/gemini-2.5-flash` |
| `QUERYGATE_MODE` | `--mode` | `auto` (default): use the LLM if a model and key are available, otherwise rules-only with a notice. `rules`: never call an LLM. `llm`: require the LLM (error if unavailable) |
| `QUERYGATE_API_KEY` | | API key passed to LiteLLM (overrides provider variables) |
| `QUERYGATE_API_BASE` | `--api-base` | Base URL for self-hosted or Ollama endpoints |
| `QUERYGATE_TIMEOUT` | `--timeout` | LLM request timeout in seconds (default 60) |
| `QUERYGATE_SUGGEST` | `--suggest` / `--no-suggestions` | `1` / `true` / `yes`: when the LLM raises a warning, make one more call for a suggested fix. Default off |
| `QUERYGATE_SCHEMA` | `--schema` / `--no-schema` | Schema file(s) for the schema-aware checks, separated by `:` (`;` on Windows). Default: `./querygate-schema.{sql,json,yaml,yml}` if present, else an active SparkSession's catalog |
| `QUERYGATE_ENV_FILE` | `--env-file` | Explicit `.env` file to load (default: `./.env` if present) |
| `QUERYGATE_DOTENV` | | Set to `0` / `false` / `no` to disable `.env` loading |
| `GEMINI_API_KEY` / `GOOGLE_API_KEY`, `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, ... | | Provider keys, read by LiteLLM from its standard variables |

### .env file

QueryGate reads a `.env` file from the **current working directory**, if one exists. It does not search parent
directories. This needs no extra dependency.

```dotenv
# .env  (never commit this file)
QUERYGATE_MODEL=gemini/gemini-2.5-flash
GEMINI_API_KEY=your-key-here
# or: QUERYGATE_MODEL=openai/gpt-4o-mini and OPENAI_API_KEY=...
```

- **Precedence:** keyword arguments and CLI flags win over real environment variables, which win over `.env`
  values. A `.env` file only fills in variables that are not already set.
- **Another file:** `QUERYGATE_ENV_FILE=/path/to/file` or `querygate check --env-file PATH ...`. An explicit file must
  exist. A missing default `./.env` is silently ignored.
- **Opt out:** set `QUERYGATE_DOTENV=0` (or `false` / `no`).
- **Format:** `KEY=VALUE`, optional `export`, single or double quotes (`\n` escapes in double quotes), `#` comments. Values are never logged.
- Keep `.env` out of version control: add it to `.gitignore`.

LLM calls use temperature 0 and request JSON output where the provider supports it. Otherwise QueryGate extracts
the JSON from the text reply. If an LLM call fails in `auto` mode, the rules-only result is returned with a notice.

### Verbose output

`querygate check -v` prints a trace of every stage to **stderr**, so `--json` output on stdout stays valid JSON.
`-vv` also prints the raw LLM response (truncated to 2,000 characters). From Python, every `Result` carries the same
information in `result.trace` (a list of per-stage records).

```text
$ querygate check -v --model gemini/gemini-2.5-flash orders.sql
[querygate] orders.sql
  config: .env: /work/project/.env (keys: GEMINI_API_KEY, QUERYGATE_MODEL)
          mode: auto -> llm (LLM available)
          model: gemini/gemini-2.5-flash; API key: found via GEMINI_API_KEY (from .env); timeout: 60.0s
  input: 132 -> 131 chars (whitespace / trailing ';' removed)
  parser: parsed (0.41 ms)
  rules: no findings (0.62 ms)
  llm: called model validator on gemini/gemini-2.5-flash (2310 ms)
    tokens: prompt 9120, completion 96, total 9216
    response_format: json_object; JSON: parsed directly
    verdict: warning
    summary: Query is syntactically valid Spark SQL.
    warning: SUM(o.amount) after joining order_items counts each order once per item ...
  merge: kept llm:warning
  final: warning (exit code 1; decided by model_validator)
```

The trace never contains secret values. It shows **which variable** supplied the API key, never the key itself,
and `api_base` is reduced to scheme and host. As a safeguard, any known secret value is scrubbed (`[REDACTED]`) from
the verbose output, the raw response and the JSON output. Known secrets are the key in use, plus values of
environment or `.env` variables whose names contain KEY, TOKEN, SECRET, PASSWORD, CREDENTIAL or AUTH.

### Providers

Any model [LiteLLM supports](https://docs.litellm.ai/docs/providers), for example:

| Provider | Model string | Key |
|---|---|---|
| Google Gemini | `gemini/gemini-2.5-flash` | `GEMINI_API_KEY` or `GOOGLE_API_KEY` |
| OpenAI | `openai/gpt-4o-mini` | `OPENAI_API_KEY` |
| Anthropic | `anthropic/claude-sonnet-4-5` | `ANTHROPIC_API_KEY` |
| Ollama (local) | `ollama/llama3.1` | none; set `QUERYGATE_API_BASE=http://localhost:11434` |

## Accuracy and models

The published benchmark results ([`benchmark/results/report.md`](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/benchmark/results/report.md),
DOI above) were measured with **gemini-2.5-flash** against Apache Spark 4.0.1 ground truth. Quality varies by
model: smaller or local models may miss more problems or produce more false warnings. The rules layer gives the
same results with any model, or with none. The benchmark report also compares QueryGate with external
baselines, including the same model with a plain prompt (summary in [Benchmark at a glance](#benchmark-at-a-glance)).

## Privacy

In `rules` mode nothing leaves your machine. In `llm` and `auto` mode, **the SQL text is sent to the model
provider you configure** (or to your own endpoint with `QUERYGATE_API_BASE`). QueryGate sends no data
itself and has no telemetry. Use `--mode rules` (or `QUERYGATE_MODE=rules`) for queries that must not leave your
environment.

## Repository layout

```
src/querygate_spark/   the library (published to PyPI)
tests/                 unit tests (no network)
benchmark/             queries, Spark ground truth, harness and results (not shipped in the package)
examples/adk_agent/    the original Google ADK runtime, kept as an optional example
examples/langchain/    QueryGate as a LangChain agent middleware for text-to-SQL, with an offline demo
demo/                  the README demo GIF, its SQL files and the scripts that record it
```

## Citation

If you use QueryGate or its benchmark, please cite it via the DOI above (see [CITATION.cff](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/CITATION.cff)).

## License

Apache License 2.0 (see [LICENSE](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/LICENSE)). Benchmark queries and results under `benchmark/` are licensed CC BY 4.0
(see [benchmark/LICENSE-DATA](https://github.com/vchaurasia95/querygate-spark-sql/blob/master/benchmark/LICENSE-DATA)).
