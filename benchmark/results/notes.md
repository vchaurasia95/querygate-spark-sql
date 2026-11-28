## Findings

- **False alarms fixed.** v0.2 has 0 false alarms on both splits (v0.1: 7 on dev, 2 on held-out).
  Held-out near-misses that v0.1 wrongly flagged (alias in HAVING, lateral alias) now pass.
- **Held-out catches unchanged.** Both versions catch 12 of 18 faulty held-out queries.
  Every parse, analysis, aggregation and alias error is caught by both.
- **The runtime gap is still open.** 7 held-out faults pass Spark's own EXPLAIN and only fail at
  compute time. Both versions catch 1 of them (regex with an unclosed group on a column) and miss the other 6:
  CAST/to_date of string columns, divide by a column expression, element_at out of bounds, INT
  overflow, and a bad date_format letter. Five of those six return silent NULLs or wrap around with ANSI off.
  Without data or a schema, the model treats them as valid, which is defensible from the SQL text alone.
  This is the category where a pre-compute validator could add value over EXPLAIN, and neither version delivers it yet.
- **Regressions on dev (2).** v0.2 now misses `agg_no_groupby` (1 of 3 runs flagged) and
  `window_in_where` (0 of 3), both of which v0.1 caught. They are semantic errors (missing GROUP BY, window function in WHERE)
  that Spark rejects at analysis. They are still covered by rules in the prompt, but the new "valid in Spark 4.x" list
  appears to make the model more lenient. Spark's own EXPLAIN catches both before compute. The prompt was
  not re-tuned after the held-out split was frozen.
- **Flips.** v0.2 flipped on 2 queries (dev `agg_no_groupby`, held-out `h_nested_agg`); v0.1 flipped on 1
  (held-out `h_date_format_bad_letter`). This is with temperature 0.
- **Crashes.** v0.1 crashed on `map_odd` in all 3 runs (SQLGlot IndexError). v0.2 routes it to the model and catches it.
- **Latency.** Gatekeeper median is about 2.1-2.3 s and p95 about 3.8-4.4 s, versus a 7-17 ms median for Spark EXPLAIN on these
  one-row temp views. The EXPLAIN times are a lower bound; a real catalog adds metastore lookups.
- **Message proxies.** Gatekeeper summaries are about a third the length of Spark's errors (median 62 vs 195
  chars) and never contain internal markers. Spark's do in 30 of 32 cases (mostly `[ERROR_CLASS]` + `SQLSTATE`;
  Py4J runtime errors also carry Java stack traces). Spark names the offending token more often (27/32 vs 23/32).
  The proxy is a keyword match, and some Gatekeeper summaries describe the problem without repeating the token.
  For the 6 runtime misses, Gatekeeper's message is "Query is syntactically valid", and those rows are left in
  the blind pairs on purpose. Clarity ratings are pending Vishal's blind review of `v0.2/message_pairs.md`.

## Decisions on ambiguous points

- **v0.1 held-out run:** used `harness/gatekeeper_v01.py` against a git worktree of tag `v0.1-baseline`
  (outside the repo), with agents rebuilt using v0.1's intended generation config. This matches how the dev
  pilot ran. The tag's own agent.py would silently run with default settings.
- **v0.1 dev results** are copied from the pilot (`v0.1-dev-pilot/`). The first 18 run-1 records came from the
  free tier before billing was enabled.
- **Scoring truth** is Spark's measured ANSI-on outcome, not the header label. The only header mismatch is
  `h_trailing_comma`: Spark parses `FROM` as a column name and fails at analysis rather than parse.
- **Pilot "faulty" queries that Spark accepts** (6) are filed under `queries/valid` and count as near-misses.
- **Prompt corrections beyond the brief's list**, all verified against Spark 4.0.1: `COUNT(*) name` and
  `substring(123, ...)` flipped to valid; `SET k =` flipped to valid; the example `CAST('128' AS TINYINT)` that
  was labeled valid changed to '127'; the `>>` and JOIN-without-ON summaries corrected; `DESCRIBE t formatted` removed.
  `SELECT COUNT(*) FROM` (Spark reads FROM as an alias and runs it) was kept as invalid, because it is almost certainly a typo.
- **Internal-marker proxy:** the brief's bare `"at "` and `"["` would match ordinary English ("at or near", lists),
  so stack frames are matched as `at pkg.Class(` and brackets as `[ERROR_CLASS]` identifiers.
- **Blind pairs** use v0.2 run-1 summaries. Spark text over 1200 chars is cut, and the cut is marked.
- **EXPLAIN** is measured as analysis + optimizedPlan + executedPlan on a fresh DataFrame. DDL is planned with
  `EXPLAIN` text and not executed.
- **Commit message erratum:** the held-out commit says "9 near-misses and 3 controls"; the files hold 10 near-misses
  and 2 controls (`h_v_cross_join`, `h_v_regexp_ok`). The queries themselves are as committed.
