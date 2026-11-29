# External baselines: pre-registered scoring

Written and committed **before** any baseline was run. The baselines run on every
frozen split: dev (30), heldout (30), heldout2 (40) and heldout3 (60), plus
wrong_dev (10) reported only as a note. Ground truth is the same as for QueryGate:
Spark 4.0.1 with ANSI on (`results/spark-4.0.1`, `results/wrong-answer-truth`).

Each baseline's output for a query is mapped to one verdict, then scored exactly
like QueryGate:

- **invalid**: the tool says the query will fail or is certainly wrong
- **warning**: the tool flags a likely problem, but not with certainty
- **valid**: no relevant finding

Faulty query flagged invalid or warning = hit. Faulty query passed as valid = miss.
Correct query flagged invalid = false alarm. Correct query flagged warning = noise.
Plain-LLM flips are counted over 3 runs.

On heldout3, a hit must name the actual bug (the query's `fault` header). The check
is strict and done by hand, as for v0.4, with notes in
`results/baselines/right_reason.json`. Otherwise it is counted as
"flagged, wrong reason".

## Spark EXPLAIN

EXPLAIN fails (analysis, optimizer or physical planning) → invalid; otherwise valid.
Taken from the existing truth files: `explain_ok` with ANSI on.

## SQLFluff (version recorded in the results; `--dialect sparksql`)

`sqlfluff lint --dialect sparksql --format json`, one query per file.

- A parse or lex error (codes `PRS`, `LXR`, or an unparsable section) → **invalid**.
- Otherwise, a violation of a **correctness rule** → **warning**. These rules are fixed
  before running. The groups are taken whole as instructed (ambiguous `AM*`,
  references `RF*`), plus four others that concern correctness rather than style:
  - `AM01`–`AM09`: all ambiguous.* rules, including AM07 (set operations with
    different column counts), AM08 (implicit cross join) and AM09 (LIMIT without
    ORDER BY)
  - `RF01`–`RF07`: all references.* rules, including RF01 (reference to an object
    not in FROM) and RF02 (unqualified references when several tables are selected)
  - `CV05`: comparison with NULL using `=` / `<>`
  - `AL04`: duplicate table aliases in one clause
  - `AL08`: duplicate column aliases
  - `ST11`: a joined table that is never referenced
- All other rules (aliasing style, capitalisation, layout, conventions other than
  CV05, structure other than ST11, Jinja and dialect-specific rules) → ignored.
- **"All rules" variant**, reported separately to show noise: any violation of any
  rule → warning (parse errors → invalid).

## sqlsure (version recorded; `check(sql, model, dialect="spark")`)

Run with a minimal declared rulebook for each toy schema (see `sqlsure/README.md`).
Mapping by severity:

- `error` (FANOUT, CHASM, ADDITIVITY, SEMI_ADDITIVE, JOIN_KEY, CROSS_JOIN at error) → **invalid**
- `warning` WEIGHTED_AVG → **warning**
- **"Can't verify"** → **valid**, counted separately. This covers UNDECLARED_JOIN, and
  CROSS_JOIN at warning severity, which sqlsure emits when it cannot see the join
  columns (CTE or derived tables).
- `policy` (SENSITIVE_COLUMN) → not used (no sensitive columns are declared).
- sqlsure raising an exception (it cannot parse the query) → **valid**, counted
  separately as "could not analyse".

## Plain LLM (no rules, no examples, no hazard list)

Same model and settings as QueryGate: gemini-2.5-flash, temperature 0, top_p 0.9,
top_k 1, JSON output, called directly through google-genai (no ADK, no SQLGlot, no
rules). The exact prompt is `plain_llm_prompt.txt`, with the query appended. The
response JSON `{"verdict": ..., "reason": ...}` is mapped directly: invalid / warning /
valid. Anything else counts as error (no verdict). 3 runs per query, majority verdict.

## Reporting

One table per split with these columns: Spark EXPLAIN, SQLFluff (correctness rules),
SQLFluff (all rules), sqlsure, plain LLM, rules-only, v0.3 and v0.4. Plus:

- the key heldout3 comparison (the 20 queries Spark runs without error and the rules
  miss)
- a per-category breakdown on heldout3 for sqlsure, plain LLM and v0.4
- every query where a baseline beats v0.4

## Addendum (written after running; the pre-registered text above is unchanged)

1. **sqlsure FANOUT at warning severity.** sqlsure 0.1.1 also emits FANOUT at
   `warning` severity (for COUNT after a one-to-many join), which the list above did
   not name. It was mapped to **warning** under the general "map by severity" rule.
   "Can't verify" remained exactly UNDECLARED_JOIN and CROSS_JOIN at warning.
2. **Plain-LLM API version.** The first plain-LLM run failed on every request with HTTP
   400 ("JSON mode is not enabled for api version v1"), because google-genai 3.x
   defaults to API v1. No model output was produced. The client was pinned to API
   `v1beta` (as ADK uses) and all 3 runs were redone. The prompt, model and settings
   were not changed.
