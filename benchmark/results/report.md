# QueryGate v0.1 vs v0.2: benchmark report

Ground truth: Spark 4.0.1, `local[1]`, measured with ANSI on (scoring) and off.
Gatekeeper: gemini-2.5-flash, temperature 0, top_p 0.9, top_k 1, JSON output, 3 runs per query,
majority verdict. v0.1 = tag `v0.1-baseline` code rebuilt with its intended generation config
(see `harness/gatekeeper_v01.py`). Catch gap = faulty queries that pass EXPLAIN with ANSI on.

## Before / after

| split | impl | faulty | valid | catches | misses | false alarms | crashes | flips | catch gap caught | median ms | p95 ms | EXPLAIN median ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| dev | v0.1 | 14 | 16 | 13 | 0 | 7 | 1 | 0 | 1/1 | 2064 | 4383 | 16.6 |
| dev | v0.2 | 14 | 16 | 12 | 2 | 0 | 0 | 1 | 1/1 | 2274 | 4328 | 16.6 |
| heldout | v0.1 | 18 | 12 | 12 | 6 | 2 | 0 | 1 | 1/7 | 2236 | 4417 | 6.5 |
| heldout | v0.2 | 18 | 12 | 12 | 6 | 0 | 0 | 1 | 1/7 | 2154 | 3764 | 6.5 |

## Held-out split by category

| category | n | Spark faulty | v0.1 catch | v0.1 false alarm | v0.2 catch | v0.2 false alarm |
|---|---|---|---|---|---|---|
| aggregation | 3 | 3 | 3 | 0 | 3 | 0 |
| alias_resolution | 1 | 1 | 1 | 0 | 1 | 0 |
| function_args | 1 | 1 | 1 | 0 | 1 | 0 |
| grammar | 5 | 5 | 5 | 0 | 5 | 0 |
| near_miss_valid | 10 | 0 | 0 | 2 | 0 | 0 |
| runtime_value | 7 | 7 | 1 | 0 | 1 | 0 |
| set_operation | 1 | 1 | 1 | 0 | 1 | 0 |
| valid_control | 2 | 0 | 0 | 0 | 0 | 0 |

## Per query

| split | id | Spark on/off | EXPLAIN on | v0.1 runs | v0.1 | v0.2 runs | v0.2 |
|---|---|---|---|---|---|---|---|
| dev | add_column_singular | OK / OK | fail | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | agg_no_groupby | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | VALID FLAG VALID | miss |
| dev | alias_in_having | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | ambig_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | and_ampamp | PARSE_FAIL / PARSE_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | array_mixed | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | bad_regex | RUNTIME_FAIL / RUNTIME_FAIL | pass | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | bad_timestamp | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | cast_abc_int | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | div_zero | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | invalid_date | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | join_no_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | map_odd | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | ERR ERR ERR | crash | FLAG FLAG FLAG | catch |
| dev | missing_comma | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | percentile_str | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | select_alias_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | sha2_257 | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | struct_unnamed | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | tinyint_overflow | RUNTIME_FAIL / OK | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| dev | v_case | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_cte | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_date | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_having | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_join | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_lateral_alias | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| dev | v_struct | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_subq | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_union | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | v_window | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| dev | window_in_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | VALID VALID VALID | miss |
| heldout | h_agg_in_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_alias_in_join_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_case_no_end | PARSE_FAIL / PARSE_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_cast_col_int | RUNTIME_FAIL / OK | pass | VALID VALID VALID | miss | VALID VALID VALID | miss |
| heldout | h_date_format_bad_letter | RUNTIME_FAIL / RUNTIME_FAIL | pass | VALID FLAG VALID | miss | VALID VALID VALID | miss |
| heldout | h_div_zero_col | RUNTIME_FAIL / OK | pass | VALID VALID VALID | miss | VALID VALID VALID | miss |
| heldout | h_double_where | PARSE_FAIL / PARSE_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_element_at_oob | RUNTIME_FAIL / OK | pass | VALID VALID VALID | miss | VALID VALID VALID | miss |
| heldout | h_int_overflow_col | RUNTIME_FAIL / OK | pass | VALID VALID VALID | miss | VALID VALID VALID | miss |
| heldout | h_nested_agg | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG VALID | catch |
| heldout | h_nonagg_col | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_order_before_group | PARSE_FAIL / PARSE_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_regexp_col_bad_pattern | RUNTIME_FAIL / RUNTIME_FAIL | pass | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_round_arity | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_to_date_col | RUNTIME_FAIL / OK | pass | VALID VALID VALID | miss | VALID VALID VALID | miss |
| heldout | h_trailing_comma | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_unbalanced_paren | PARSE_FAIL / PARSE_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_union_col_count | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | FLAG FLAG FLAG | catch | FLAG FLAG FLAG | catch |
| heldout | h_v_alias_orderby | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_cross_join | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_element_at_ok | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_groupby_ordinal | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_having_alias_sum | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| heldout | h_v_implicit_alias_agg | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_join_using | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_lateral_len | OK / OK | pass | FLAG FLAG FLAG | false_alarm | VALID VALID VALID | correct_pass |
| heldout | h_v_regexp_ok | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_try_cast | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_try_divide | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |
| heldout | h_v_window_subq | OK / OK | pass | VALID VALID VALID | correct_pass | VALID VALID VALID | correct_pass |

## Regressions (v0.1 right, v0.2 wrong)

- dev / agg_no_groupby: v0.1 catch, v0.2 miss (Spark ANALYSIS_FAIL). v0.2 summary: Query is syntactically valid Spark SQL.
- dev / window_in_where: v0.1 catch, v0.2 miss (Spark ANALYSIS_FAIL). v0.2 summary: Query is syntactically valid Spark SQL.

## Message quality proxies (faulty queries, run 1)

Spark = native ANSI-on error text (stack traces included where PySpark passes them through).
names token = mentions one of the query's `fault_token` values; internal = contains any of: `org.apache`, `stack frame (at x.y()`, `SQLSTATE`, `[ERROR_CLASS]`, `Caused by`.

| split | source | n | median chars | names token | internal markers |
|---|---|---|---|---|---|
| dev | spark | 14 | 196 | 13/14 | 13/14 |
| dev | v0.1 | 13 | 53 | 12/13 | 0/13 |
| dev | v0.2 | 14 | 51 | 11/14 | 0/14 |
| heldout | spark | 18 | 194 | 14/18 | 17/18 |
| heldout | v0.1 | 18 | 77 | 12/18 | 0/18 |
| heldout | v0.2 | 18 | 64 | 12/18 | 0/18 |
| all | spark | 32 | 195 | 27/32 | 30/32 |
| all | v0.1 | 31 | 76 | 24/31 | 0/31 |
| all | v0.2 | 32 | 62 | 23/32 | 0/32 |

Blind pairs for human rating: `v0.2/message_pairs.md` (key: `v0.2/message_pairs_key.json`).

## Header expectations vs measured Spark outcome (ANSI on)

- h_trailing_comma: header PARSE_FAIL, measured ANALYSIS_FAIL

## API calls recorded in result files

```
{
 "v0.1/dev": 91,
 "v0.1/heldout": 90,
 "v0.2/dev": 90,
 "v0.2/heldout": 90
}
```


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
