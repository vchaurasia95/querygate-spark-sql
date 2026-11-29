# Changelog

All notable changes to `querygate-spark`.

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

- Library `querygate_spark` with `validate(sql, *, model=None, mode=None, api_key=None, api_base=None,
  timeout=None)`, returning a `Result` (verdict valid / warning / invalid / error, messages with their source,
  stage, latencies, model, raw response, notice).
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
