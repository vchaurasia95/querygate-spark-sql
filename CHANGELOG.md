# Changelog

All notable changes to `querygate-spark`.

## Unreleased
- **`join_type_mismatch` (schema-aware).** A join condition (ON, USING, or an equality between two tables in WHERE)
  that compares columns of different types per the schema, such as a STRING `customer_id` with a BIGINT one. Spark
  casts the STRING side: with ANSI on (the default from Spark 4.0) a value that does not parse fails the query with
  CAST_INVALID_INPUT; with ANSI off it becomes NULL and the row silently drops out of an inner join. Warning for
  STRING against a number, date, timestamp or boolean, and for a number against a boolean (fails only with ANSI on);
  invalid for a number against a DATE / TIMESTAMP or BINARY against a non-string (DATATYPE_MISMATCH at analysis).
  Checked on Spark 4.0.1 with ANSI on and off. Types follow subqueries and CTEs: a column passed through (by name,
  renamed, or via `*`, across chained CTEs) keeps its table's type, `CAST(x AS t)` has type t, and a UNION column is
  typed when all branches agree; the message names where the column comes from. Silent when either type is unknown
  (an expression, or a table without column types), and when one side of the join has an explicit CAST.

## 0.7.2 (2026-12-04)
- `join_fanout`: a derived table filtered to the first `ROW_NUMBER()` of each partition (`rn = 1`, `rn <= 1`, or
  `QUALIFY ROW_NUMBER() ... = 1`) is keyed by its PARTITION BY columns. The common "latest row per user" dedup no
  longer raises a false fan-out warning when the base table's key passes through (`SELECT *, ROW_NUMBER() ...`),
  and a dedup at a finer grain than the join (PARTITION BY user_id, country; joined on user_id) is now caught.
  `RANK()` / `DENSE_RANK()` = 1 is not treated as unique (ties).

## 0.7.1 (2026-12-04)
- `join_fanout` message: the joined table's key is no longer printed in double parentheses
  ("does not fix its key (item_id)"; several keys: "one of its keys (a) or (b)").

## 0.7.0 (2026-12-04)
- **Keys from dbt.** In a dbt project folder (`dbt_project.yml`), `target/manifest.json` is read automatically: keys
  from `unique` and dbt_utils `unique_combination_of_columns` tests (not ones with a `where`), and `primary_key` /
  `unique` constraints; columns from the documented ones. A manifest can also be passed with `--schema`.
- **`querygate schema export`** writes `querygate-schema.sql` (CREATE TABLE with PRIMARY KEY / UNIQUE) from a Spark or
  Databricks session: `--database` (repeatable, default the current one), `--table`, `-o` (`-` for stdout). Python:
  `schema.export_schema()`, `schema.to_ddl()`.
- **Schema-aware checks (optional).** With a schema, three more rules run with no LLM: `join_fanout` (warning:
  SUM / AVG / COUNT(col) over rows a join repeats, because a joined table is not joined on one of its keys),
  `unknown_column` (invalid) and `unknown_table` (warning). The schema is found automatically:
  `querygate-schema.sql` (CREATE TABLE, keys from PRIMARY KEY / UNIQUE), `querygate-schema.json` / `.yaml` (keys
  only is fine), `QUERYGATE_SCHEMA`, or an active SparkSession's catalog (only the tables a query reads, cached;
  Unity Catalog key constraints). Explicit: `validate(sql, schema=...)`, `--schema PATH`, `--no-schema`. In LLM mode
  the schema of the referenced tables follows the SQL in the user message; the detection prompt is unchanged.
  When every table the query reads has a known key, an LLM warning about fan-out is dropped and the `join_fanout`
  rule decides alone. Without a schema nothing changes. `-v` shows a `schema` stage.
- **Benchmark (`benchmark/fanout`):** misqal's external fan-out benchmarks (arXiv:2611.29009). With declared keys, rules
  mode flags 53 of 69 trapped BIRD-FanOut dev queries and 0 of 69 corrected ones (0.6: 0 of 69; LLM mode without a
  schema: 6 of 69). GrainTraps: 28 of 56 trapped, 0 of 59 clean.
- Community files: `CODE_OF_CONDUCT.md` (Contributor Covenant 2.1), `CONTRIBUTING.md`, `SECURITY.md` (GitHub
  private vulnerability reporting), `ACCESSIBILITY.md`, issue templates (bug report, feature request, false
  positive / false negative) and a pull request template.
- **Example (`examples/langchain`):** `QueryGateMiddleware`, a LangChain 1.x agent middleware that checks the SQL in
  each tool call before the tool runs and sends QueryGate's reason back to the model when it blocks one. Includes
  an offline demo (scripted model, local Spark if installed), tests, and a README section. CI installs LangChain
  for these tests; it is not a package dependency.
- README: a benchmark headline at the top (rules alone vs rules + LLM, with the plain-LLM comparison), a
  "Try it without installing" pipx/uvx one-liner, and a "Plain-language errors" example (Spark's parse error, the
  parser message in rules mode, the LLM explanation), with `demo/unclosed_in.sql`.
- README: states plainly that LLM mode needs `pip install "querygate-spark[llm]"`; without it `--mode llm` returns
  `error` and `auto` stays rules-only.
- **Benchmark (`benchmark/extra`):** a separate 19-query set (extra1) with corrected labels, Spark 4.0.1 ground
  truth and 0.6.0 results. Rules: 6 of 9 real bugs caught, 0 false positives. Rules + LLM (3 runs): 8 of 9 in every
  run, 0 false positives. Not held out and not part of the published benchmark numbers.

## 0.6.0 (2026-11-30)
- **Behaviour change: suggested fixes are opt-in.** 0.5.0 showed a suggested fix by default; 0.6 does not.
  Turn them on with `--suggest`, `QUERYGATE_SUGGEST=1` or `validate(sql, suggest=True)`. `--no-suggestions` now
  turns them off even when `QUERYGATE_SUGGEST` is set. The pre-commit hook (rules mode) is not affected.
- **Fixes come from a separate LLM call.** When suggestions are on and the model validator raises a warning,
  QueryGate makes one more call with a new fix-suggester prompt (`prompts/fix_suggester.py`) that sees the SQL and
  the warning. Detection uses the 0.5.0 model-validator prompt unchanged; any `suggestion` it returns is ignored.
  Reason: in three experiments, small edits to fix wording inside the detection prompt each flipped 2 borderline
  heldout3 catches. A failed suggestion call never changes the verdict (the CLI shows a note).
- `-v` shows whether suggestions are on and a `suggest` stage; `-vv` adds its raw response. `latency_ms` has a
  `suggest` entry when the call runs.
- **Benchmark (`benchmark/results/v0.6-wrong`):** heldout3, 3 runs with `--suggest`. Detection 32/36 caught (v0.5b: 33/36) with the same prompt; the only changes are two ids that already varied between runs. Hand-graded fixes on the 26 LLM-warned faulty ids: 23 correct, 2 minor, 1 wrong (a guessed `p.id` join key). No suggestion uses SUM(DISTINCT), "aggregate the parent table", `<=` on a date for a timestamp, or `tags[size(tags) - 1]`. The suggestion call ran on 71 of 180 records, median 1.8 s.
- Benchmark harness: `--suggest` for `--impl pkg`; records `latency_ms.suggest`.

## 0.5.0
- **Suggested fixes are a separate field.** LLM warnings now return the finding (`Message.text`) and an optional
  fix (`Message.suggestion`, `"suggestion"` in `--json`). The CLI prints it labelled "unverified, check against
  your schema"; `--no-suggestions` hides it from text output.
- **Model validator prompt:** `warning_message` describes the problem only; the new `suggestion` field must use
  known-safe patterns, must not invent table or column names, must never use DISTINCT / SUM(DISTINCT ...) to undo
  join duplicates, and should be left out when the model is not confident. The few-shot examples are unchanged
  from v0.4: moving their fixes into a `suggestion` field cost 2 heldout3 catches in an ablation (both are
  borderline queries that small wording changes flip). Motivated by a hand check of v0.4 fixes on heldout3
  (`benchmark/results/v0.4-wrong/fix_quality.md`): 3 of 33 suggested fixes were wrong.
- **Benchmark (`benchmark/results/v0.5b-wrong`, `v0.5b-regression`):** heldout3 verdicts identical to v0.4 on all
  60 queries (33/36 caught, 0 false alarms, 3 noise); hand-checked fixes: 29 correct, 2 minor, 2 wrong (v0.4: 27 /
  3 / 3). Earlier splits (1 run): heldout2 +1 catch (h2_int_add_overflow), dev60 +1 noise (sha2_257). The prompt
  was revised after seeing heldout3, so heldout3 is not blind for this change.
- Benchmark harness records `suggestions` per run.

- `.pre-commit-hooks.yaml`: a `querygate` hook for [pre-commit](https://pre-commit.com) (rules mode by default).
- README: demo GIF, a benchmark summary table near the top, and a pre-commit Quickstart.
- `demo/`: the SQL files behind the demo, a `vhs` tape, and `render_gif.py`, which renders the GIF from a live run.

## 0.4.3 (2026-11-29)

README fixes for the PyPI page; no code changes.

- Fixed a broken inline code span in the ".env file" section (a literal line break where `\n` was meant).
- Links to `CITATION.cff`, `LICENSE` and `benchmark/LICENSE-DATA` are now absolute GitHub URLs, so they work on
  PyPI.
- The Python example now defines `sql` before using it, and notes that `latency_ms` has an `llm` entry only when
  the LLM was called.

## 0.4.2 (2026-11-29)

- **Verbose mode.** `querygate check -v` prints a per-stage trace to stderr:
  - config: the .env file and loaded key names, the resolved mode and why, the model, which variable supplied the
    API key, api_base (scheme and host only)
  - input normalization
  - parser result and timing
  - each rule finding, and whether it short-circuited the LLM
  - the LLM call: which prompt, model, verdict, summary or warning, token usage, JSON fallback used, errors
  - merge and dedup decisions
  - final verdict and exit code
  `-vv` adds the raw LLM response (truncated to 2,000 chars). `--json` stdout stays clean.
- `Result.trace`: the same per-stage records, always populated, from the Python API.
- **Redaction safeguard.** Known secret values (the API key in use, and values of environment or .env variables
  whose names contain KEY, TOKEN, SECRET, PASSWORD, CREDENTIAL or AUTH) are replaced with `[REDACTED]` in the trace,
  the raw response, messages and the JSON output.

## 0.4.1 (2026-11-29)

- **.env support** with no new dependency. QueryGate reads `./.env` from the current working directory (no
  search of parent directories) once per process, on the first `validate()` call or CLI run. It fills in only
  variables that are not already set: kwargs and CLI flags win over real environment variables, which win over
  `.env`.
  - Explicit file: `QUERYGATE_ENV_FILE` or `querygate check --env-file PATH` (must exist).
  - Opt out: `QUERYGATE_DOTENV=0`.
  - Built-in parser: `KEY=VALUE`, `export`, single and double quotes (`\n` escapes in double quotes), `#`
    comments. Malformed lines are skipped. Values are never logged.
- The sdist excludes `.env` files explicitly.

## 0.4.0 (2026-11-28)

First PyPI package (published to TestPyPI only).

- Library `querygate_spark` with
  `validate(sql, *, model=None, mode=None, api_key=None, api_base=None, timeout=None)`, returning a `Result`
  (verdict valid / warning / invalid / error, messages with their source, stage, latencies, model, raw response,
  notice).
- Pipeline: SQLGlot parser, then deterministic rules (no schema, no network), then an optional LLM. A certain
  rule finding skips the LLM call. Rule warnings and the LLM's warning are merged.
- LLM calls through LiteLLM (any provider, including Ollama), replacing the Google ADK runtime. The prompts are
  byte-identical to the benchmarked v0.4 prompts. Temperature 0, JSON output where supported, robust JSON
  extraction otherwise. The ADK runtime remains as an optional example in the repository.
- Configuration through `QUERYGATE_MODEL`, `QUERYGATE_MODE` (auto / rules / llm), `QUERYGATE_API_KEY`,
  `QUERYGATE_API_BASE`, `QUERYGATE_TIMEOUT`, or kwargs / CLI flags. Auto mode falls back to rules-only with a
  notice when no model, key or litellm is available.
- CLI `querygate check FILE... | -` with `--model`, `--mode`, `--api-base`, `--timeout`, `--json`. Exit codes 0
  valid, 1 warning, 2 invalid, 3 error.
- Input normalization (whitespace and trailing `;`), matching the benchmark harness.
- Core dependency: sqlglot only. Extra `llm`: litellm.
