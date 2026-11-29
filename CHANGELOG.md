# Changelog

All notable changes to `querygate-spark`.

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
