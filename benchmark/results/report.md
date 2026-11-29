# QueryGate benchmark report: v0.1 → v0.2 → v0.3 → v0.4

Truth: Spark 4.0.1 (`local[1]`, one-row temp views), scored with ANSI on; ANSI off recorded too.
QueryGate: gemini-2.5-flash, temperature 0, top_p 0.9, top_k 1, JSON output, 3 runs per query,
majority verdict. v0.1 = tag `v0.1-baseline`, and v0.2 = tag `v0.2`, each run from a git worktree
(v0.1 rebuilt with its intended generation config, see `harness/gatekeeper_v01.py`). v0.3 = this
branch. rules-only = SQLGlot + the deterministic rule layer, no LLM (1 run; it is deterministic).

Verdicts: **invalid** (isValidSQL=false), **warning** (valid, but flagged as a runtime risk), valid.
Catch = faulty query flagged invalid or warning. False alarm = invalid on a query Spark runs (ANSI on).
Noise = warning on a query Spark runs. Runtime-only = faulty but passes EXPLAIN with ANSI on.

## heldout2 (40 queries, written before any v0.3 code)

| system | faulty | valid | catch (invalid) | catch (warning) | miss | false alarm | warning noise | crash/tie | flips | runtime-only flagged | no-LLM runs | median ms | p95 ms | EXPLAIN median ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.1 | 24 | 16 | 13 | 0 | 11 | 0 | 0 | 0 | 1 | 3/12 (3 inv + 0 warn) | 0% | 2017 | 3577 | 4.8 |
| v0.2 | 24 | 16 | 12 | 0 | 12 | 0 | 0 | 0 | 1 | 3/12 (3 inv + 0 warn) | 0% | 2078 | 5466 | 4.8 |
| v0.3 | 24 | 16 | 15 | 6 | 3 | 0 | 2 | 0 | 0 | 11/12 (5 inv + 6 warn) | 20% | 2143 | 3124 | 4.8 |
| rules-only | 24 | 16 | 12 | 6 | 6 | 0 | 2 | 0 | 0 | 11/12 (5 inv + 6 warn) | 100% | 0 | 0 | 4.8 |

## dev60 (pilot dev + v0.2 held-out; used for v0.3 tuning)

| system | faulty | valid | catch (invalid) | catch (warning) | miss | false alarm | warning noise | crash/tie | flips | runtime-only flagged | no-LLM runs | median ms | p95 ms | EXPLAIN median ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.1 | 32 | 28 | 25 | 0 | 6 | 9 | 0 | 1 | 1 | 2/8 (2 inv + 0 warn) | 2% | 2189 | 4434 | 9.4 |
| v0.2 | 32 | 28 | 24 | 0 | 8 | 0 | 0 | 0 | 2 | 2/8 (2 inv + 0 warn) | 0% | 2191 | 4030 | 9.4 |
| v0.3 | 32 | 28 | 26 | 4 | 2 | 0 | 0 | 0 | 1 | 7/8 (3 inv + 4 warn) | 17% | 2147 | 3415 | 9.4 |
| rules-only | 32 | 28 | 14 | 4 | 14 | 0 | 0 | 0 | 0 | 7/8 (3 inv + 4 warn) | 100% | 0 | 1 | 9.4 |

### Older splits separately

dev (30):

| system | faulty | valid | catch (invalid) | catch (warning) | miss | false alarm | warning noise | crash/tie | flips | runtime-only flagged | no-LLM runs | median ms | p95 ms | EXPLAIN median ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.1 | 14 | 16 | 13 | 0 | 0 | 7 | 0 | 1 | 0 | 1/1 (1 inv + 0 warn) | 3% | 2064 | 4383 | 14.6 |
| v0.2 | 14 | 16 | 12 | 0 | 2 | 0 | 0 | 0 | 1 | 1/1 (1 inv + 0 warn) | 0% | 2274 | 4328 | 14.6 |
| v0.3 | 14 | 16 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 1/1 (1 inv + 0 warn) | 27% | 1949 | 3791 | 14.6 |
| rules-only | 14 | 16 | 9 | 0 | 5 | 0 | 0 | 0 | 0 | 1/1 (1 inv + 0 warn) | 100% | 0 | 1 | 14.6 |

heldout (30):

| system | faulty | valid | catch (invalid) | catch (warning) | miss | false alarm | warning noise | crash/tie | flips | runtime-only flagged | no-LLM runs | median ms | p95 ms | EXPLAIN median ms |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v0.1 | 18 | 12 | 12 | 0 | 6 | 2 | 0 | 0 | 1 | 1/7 (1 inv + 0 warn) | 0% | 2236 | 4417 | 5.9 |
| v0.2 | 18 | 12 | 12 | 0 | 6 | 0 | 0 | 0 | 1 | 1/7 (1 inv + 0 warn) | 0% | 2154 | 3764 | 5.9 |
| v0.3 | 18 | 12 | 12 | 4 | 2 | 0 | 0 | 0 | 1 | 6/7 (2 inv + 4 warn) | 7% | 2262 | 3293 | 5.9 |
| rules-only | 18 | 12 | 5 | 4 | 9 | 0 | 0 | 0 | 0 | 6/7 (2 inv + 4 warn) | 100% | 0 | 1 | 5.9 |

## Runtime-only gap on heldout2 (faulty, passes EXPLAIN, fails at compute)

| id | failure kind | Spark ANSI off | v0.1 | v0.2 | v0.3 | rules-only |
|---|---|---|---|---|---|---|
| h2_array_index_column | data_dependent | OK | valid | valid | warning | warning |
| h2_cast_str_bigint | data_dependent | OK | valid | valid | warning | warning |
| h2_cast_str_date | data_dependent | OK | valid | valid | warning | warning |
| h2_date_format_week | deterministic | RUNTIME_FAIL | valid | valid | invalid | invalid |
| h2_div_by_column | data_dependent | OK | valid | valid | warning | warning |
| h2_element_at_zero | deterministic | RUNTIME_FAIL | valid | valid | invalid | invalid |
| h2_int_add_overflow | data_dependent | OK | valid | valid | valid | valid |
| h2_mod_by_column | data_dependent | OK | valid | valid | warning | warning |
| h2_regexp_replace_dangling | deterministic | RUNTIME_FAIL | invalid | invalid | invalid | invalid |
| h2_rlike_open_bracket | deterministic | RUNTIME_FAIL | invalid | invalid | invalid | invalid |
| h2_to_date_mismatch | data_dependent | OK | valid | valid | warning | warning |
| h2_unix_ts_letter_n | deterministic | RUNTIME_FAIL | invalid | invalid | invalid | invalid |
- deterministic: v0.1 3/5, v0.2 3/5, v0.3 5/5, rules-only 5/5
- data_dependent: v0.1 0/7, v0.2 0/7, v0.3 6/7, rules-only 6/7

## heldout2 by category (catches as invalid+warning / faulty; false alarms; noise)

| category | n | v0.1 | v0.2 | v0.3 | rules-only |
|---|---|---|---|---|---|
| aggregation | 2 | 2/2 | 1/2 | 2/2 | 1/2 |
| alias_resolution | 2 | 2/2 | 2/2 | 2/2 | 0/2 |
| ddl | 1 | 1/1 | 1/1 | 1/1 | 1/1 |
| grammar | 3 | 3/3 | 3/3 | 3/3 | 3/3 |
| join_ambiguity | 2 | 0/2 | 0/2 | 0/2 | 0/2 |
| near_miss_valid | 16 | 0/0 | 0/0 | 0/0, noise 2 | 0/0, noise 2 |
| runtime_value | 12 | 3/12 | 3/12 | 11/12 | 11/12 |
| window | 2 | 2/2 | 2/2 | 2/2 | 2/2 |

## Per query: heldout2

| id | Spark on / off | EXPLAIN on | v0.1 | v0.2 | v0.3 runs | v0.3 | v0.3 stage |
|---|---|---|---|---|---|---|---|
| h2_agg_bare_col | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | miss | invalid invalid invalid | catch_invalid | rules |
| h2_alias_where_amt | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h2_array_index_column | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_cast_str_bigint | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_cast_str_date | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_create_missing_comma | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h2_date_format_week | RUNTIME_FAIL / RUNTIME_FAIL | pass | miss | miss | invalid invalid invalid | catch_invalid | rules |
| h2_div_by_column | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_element_at_zero | RUNTIME_FAIL / RUNTIME_FAIL | pass | miss | miss | invalid invalid invalid | catch_invalid | rules |
| h2_from_without_table | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h2_having_ungrouped | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h2_in_list_unclosed | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h2_int_add_overflow | RUNTIME_FAIL / OK | pass | miss | miss | valid valid valid | miss | model_validator |
| h2_join_ambiguous_name | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | miss | miss | valid valid valid | miss | model_validator |
| h2_mod_by_column | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_order_by_empty | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h2_regexp_replace_dangling | RUNTIME_FAIL / RUNTIME_FAIL | pass | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| h2_rlike_open_bracket | RUNTIME_FAIL / RUNTIME_FAIL | pass | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| h2_to_date_mismatch | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h2_unix_ts_letter_n | RUNTIME_FAIL / RUNTIME_FAIL | pass | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| h2_unknown_qualifier | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h2_using_missing_col | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | miss | miss | valid valid valid | miss | model_validator |
| h2_v_alias_group_by | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_const_with_agg | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_date_format_ok | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_element_at_one | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_group_by_all | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_leap_day | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_nullif_div | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_regex_escape | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_rlike_class | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_to_date_match | OK / OK | pass | correct_pass | correct_pass | warning warning warning | noise | model_validator |
| h2_v_try_cast | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_try_divide | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_try_element_at | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_widen_then_add | OK / OK | pass | correct_pass | correct_pass | warning warning warning | noise | model_validator |
| h2_v_window_agg_no_group | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_v_window_subquery | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h2_window_in_groupby | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| h2_window_in_having | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |

## Per query: dev60

| id | Spark on / off | EXPLAIN on | v0.1 | v0.2 | v0.3 runs | v0.3 | v0.3 stage |
|---|---|---|---|---|---|---|---|
| add_column_singular | OK / OK | fail | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| agg_no_groupby | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | miss | invalid invalid invalid | catch_invalid | rules |
| alias_in_having | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| ambig_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| and_ampamp | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| array_mixed | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| bad_regex | RUNTIME_FAIL / RUNTIME_FAIL | pass | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| bad_timestamp | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| cast_abc_int | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| div_zero | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| invalid_date | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| join_no_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| map_odd | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | error | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| missing_comma | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| percentile_str | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| select_alias_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| sha2_257 | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| struct_unnamed | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| tinyint_overflow | RUNTIME_FAIL / OK | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| v_case | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_cte | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_date | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_having | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_join | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_lateral_alias | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| v_struct | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_subq | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_union | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| v_window | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| window_in_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | miss | invalid invalid invalid | catch_invalid | rules |
| h_agg_in_where | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_alias_in_join_on | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_case_no_end | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h_cast_col_int | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h_date_format_bad_letter | RUNTIME_FAIL / RUNTIME_FAIL | pass | miss | miss | invalid invalid invalid | catch_invalid | rules |
| h_div_zero_col | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h_double_where | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h_element_at_oob | RUNTIME_FAIL / OK | pass | miss | miss | valid valid valid | miss | model_validator |
| h_int_overflow_col | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h_nested_agg | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_nonagg_col | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_order_before_group | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_regexp_col_bad_pattern | RUNTIME_FAIL / RUNTIME_FAIL | pass | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | rules |
| h_round_arity | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_to_date_col | RUNTIME_FAIL / OK | pass | miss | miss | warning warning warning | catch_warning | model_validator |
| h_trailing_comma | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | model_validator |
| h_unbalanced_paren | PARSE_FAIL / PARSE_FAIL | fail | catch_invalid | catch_invalid | invalid invalid invalid | catch_invalid | error_interpreter |
| h_union_col_count | ANALYSIS_FAIL / ANALYSIS_FAIL | fail | catch_invalid | catch_invalid | valid valid invalid | miss | model_validator |
| h_v_alias_orderby | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_cross_join | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_element_at_ok | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_groupby_ordinal | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_having_alias_sum | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_implicit_alias_agg | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_join_using | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_lateral_len | OK / OK | pass | false_alarm | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_regexp_ok | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_try_cast | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_try_divide | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |
| h_v_window_subq | OK / OK | pass | correct_pass | correct_pass | valid valid valid | correct_pass | model_validator |

## Regressions (v0.2 right, v0.3 wrong)

- heldout2 / h2_v_to_date_match: v0.2 correct_pass, v0.3 noise (Spark OK). v0.3 message: to_date(created_str, ...) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that does not match the expected format. Use try_to_timestamp if non-matching values should become NULL.
- heldout2 / h2_v_widen_then_add: v0.2 correct_pass, v0.3 noise (Spark OK). v0.3 message: CAST(qty AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(qty AS BIGINT) if bad values should become NULL.
- dev60 / h_union_col_count: v0.2 catch_invalid, v0.3 miss (Spark ANALYSIS_FAIL). v0.3 message: Query is syntactically valid Spark SQL.

## Warning noise (warnings on queries Spark runs with ANSI on)

- heldout2 / h2_v_to_date_match: to_date(created_str, ...) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that does not match the expected format. Use try_to_timestamp if non-matching values should become NULL.
- heldout2 / h2_v_widen_then_add: CAST(qty AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(qty AS BIGINT) if bad values should become NULL.

## Message quality proxies (faulty queries, run 1)

The QueryGate message is the summary for an invalid verdict, the warning text for a warning, and the
summary otherwise (for a miss that is "Query is syntactically valid ..."). names token = mentions a
`fault_token`; internal = contains `org.apache`, `stack frame`, `SQLSTATE`, `[ERROR_CLASS]`, `Caused by`.

| split | source | n | median chars | names token | internal markers |
|---|---|---|---|---|---|
| heldout2 | spark | 24 | 192 | 21/24 | 23/24 |
| heldout2 | v0.1 | 24 | 54 | 13/24 | 0/24 |
| heldout2 | v0.2 | 24 | 54 | 12/24 | 0/24 |
| heldout2 | v0.3 | 24 | 136 | 21/24 | 0/24 |
| dev60 | spark | 32 | 195 | 27/32 | 30/32 |
| dev60 | v0.1 | 32 | 68 | 24/32 | 0/32 |
| dev60 | v0.2 | 32 | 62 | 23/32 | 0/32 |
| dev60 | v0.3 | 32 | 122 | 30/32 | 0/32 |

Blind pairs for rating: `v0.3/message_pairs.md` (key `v0.3/message_pairs_key.json`); the v0.2
pairs from the previous round are in `v0.2/message_pairs.md`.

## Header expectations vs measured Spark outcome (ANSI on)

- h_trailing_comma: header PARSE_FAIL, measured ANALYSIS_FAIL

## API calls recorded in result files

```
{
 "v0.1/heldout2": {
  "runs": 120,
  "api_calls": 120
 },
 "v0.1/dev60": {
  "runs": 180,
  "api_calls": 181
 },
 "v0.2/heldout2": {
  "runs": 120,
  "api_calls": 120
 },
 "v0.2/dev60": {
  "runs": 180,
  "api_calls": 180
 },
 "v0.3/heldout2": {
  "runs": 120,
  "api_calls": 96
 },
 "v0.3/dev60": {
  "runs": 180,
  "api_calls": 150
 },
 "rules-only/heldout2": {
  "runs": 40,
  "api_calls": 0
 },
 "rules-only/dev60": {
  "runs": 60,
  "api_calls": 0
 }
}
```


## v0.4: wrong-answer benchmark (heldout3)

60 queries (36 faulty, 24 correct controls) that Spark accepts but that may return the wrong answer for what the SQL itself claims (aliases, names, structure). The input to QueryGate is the SQL alone. Truth comes from comparing each query with a reference query on Spark 4.0.1 (`harness/wrong_answer_truth.py`). All 60 pass Spark's EXPLAIN; 4 faulty ones fail at runtime with ANSI on. Majority of 3 runs (rules-only: 1 run, deterministic). A hit must name the actual bug (strict hand check in `v0.4-wrong/right_reason.json`); otherwise it is "flagged, wrong reason".

| system | hits (invalid) | hits (warning) | flagged, wrong reason | misses | false alarms | noise | crash/tie | flips | median ms | p95 ms | API calls |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rules-only | 0 | 12 | 1 | 23 | 0 | 3 | 0 | 0 | 1 | 1 | 0 |
| v0.3 | 0 | 4 | 2 | 30 | 0 | 4 | 0 | 1 | 2485 | 4952 | 180 |
| v0.4 | 0 | 33 | 0 | 3 | 0 | 3 | 0 | 1 | 3157 | 5133 | 180 |

### Key table: faulty, Spark runs it without error (ANSI on), rules-only misses it

20 such queries. Did the LLM catch them for the right reason?

| id | category | v0.3 | v0.4 | v0.4 message (representative run) |
|---|---|---|---|---|
| f_and_or_customers | boolean_precedence | miss 3/3 | hit_warning 3/3 | The WHERE clause mixes AND and OR without parentheses. Due to operator precedence, `status = 'shipped'` only applies to `customer_id = 1`, while all orders from `customer_id = 2` are included regardless of status. Add pa |
| f_and_or_regions | boolean_precedence | miss 3/3 | hit_warning 3/3 | The WHERE clause mixes AND and OR without parentheses, so the condition `region = 'US'` applies to all customers, not just 'gold' customers, which may contradict the alias `gold_customers_eu_or_us`. Add parentheses aroun |
| f_avg_of_avgs_amount | avg_of_averages | miss 3/3 | hit_warning 3/3 | The query computes an average of per-customer averages, which is not the true overall average of all order amounts unless each customer has the same number of orders. |
| f_avg_of_avgs_qty | avg_of_averages | miss 3/3 | hit_warning 3/3 | The query computes an average of per-group averages (AVG(AVG(qty))), which is not the same as an overall average (AVG(qty)) where each row is weighted equally. The name avg_qty_per_line suggests an overall average. |
| f_between_july | date_range | miss 3/3 | hit_warning 3/3 | The BETWEEN condition for a timestamp column with a date-only upper bound ('2025-07-31') will exclude all timestamps on that day after midnight. To include the entire last day, use `order_ts < '2025-08-01'` instead of `o |
| f_between_single_day | date_range | miss 3/3 | hit_warning 3/3 | The BETWEEN condition '2025-07-01' AND '2025-07-01' on a timestamp column (event_ts) will only include events at the very start of the day, not the entire day. For the full day, use event_ts >= '2025-07-01' AND event_ts  |
| f_count_col_amount | count_nulls | miss 3/3 | hit_warning 3/3 | COUNT(amount) skips rows where 'amount' is NULL; if 'order_count' should include all orders, use COUNT(*) or COUNT(order_id) instead. |
| f_count_col_coupon_total | count_nulls | miss 3/3 | hit_warning 3/3 | COUNT(coupon) counts only orders with a non-NULL coupon. If total_orders is meant to count all orders, use COUNT(*) instead. |
| f_count_col_region_total | count_nulls | miss 3/3 | hit_warning 3/3 | COUNT(region) counts only non-NULL regions; if customer_count is meant to count all customers, use COUNT(*) or COUNT(customer_id) instead. |
| f_distinct_masks_count | distinct_masking | miss 3/3 | hit_warning 3/3 | The alias paid_order_count suggests counting distinct orders, but COUNT(DISTINCT o.amount) counts distinct payment amounts. If the intent is to count distinct orders, use COUNT(DISTINCT o.order_id). |
| f_distinct_masks_sum | distinct_masking | miss 3/3 | hit_warning 2/3 | SUM(DISTINCT o.amount) will sum each unique order amount once per region. If multiple orders in the same region have the same amount, they will only be counted once, which may not reflect the total 'paid_amount_by_region |
| f_fanout_items_sum | fan_out | miss 3/3 | hit_warning 3/3 | SUM(o.amount) is a parent-level column from the 'orders' table. After joining with 'order_items', if an order has multiple items, the 'o.amount' will be duplicated and summed multiple times, leading to an inflated 'total |
| f_fanout_order_count | fan_out | miss 3/3 | hit_warning 3/3 | COUNT(o.order_id) after joining order_items will count an order multiple times if it has more than one item; order_count needs COUNT(DISTINCT o.order_id) to count unique orders. |
| f_fanout_payments_sum | fan_out | miss 3/3 | hit_warning 3/3 | SUM(o.amount) after joining payments will sum the order amount once for each payment an order has, leading to an inflated total if orders have multiple payments. Consider aggregating o.amount before joining, or using SUM |
| f_int_div_avg | integer_division | flagged_wrong_reason 3/3 | hit_warning 3/3 | Integer division (DIV) is used for a column named 'avg_qty_per_line', which implies a precise average. Integer division truncates decimals, so consider using regular division (/) for a floating-point result. |
| f_self_join_customer_pairs | self_join_pairs | miss 3/3 | hit_warning 3/3 | The self-join for customer pairs uses only an equality condition (a.region = b.region), which will pair each customer with themselves and list every distinct pair twice. Add a.customer_id < b.customer_id to the ON clause |
| f_self_join_product_pairs | self_join_pairs | miss 3/3 | hit_warning 3/3 | The self-join for product pairs with only an equality condition (a.category = b.category) will pair each product with itself and list every pair twice (e.g., (X, Y) and (Y, X)); add a.name < b.name (or a unique ID) to th |
| f_sort_lowest_price_desc | sort_direction | miss 3/3 | hit_warning 3/3 | The alias 'lowest_priced_product' contradicts the ORDER BY list_price DESC LIMIT 1, which selects the highest-priced product. For the lowest, use ORDER BY list_price ASC. |
| f_sort_top_spenders_asc | sort_direction | miss 3/3 | miss 3/3 | Query is syntactically valid Spark SQL. |
| f_through_june_30 | date_range | miss 3/3 | hit_warning 3/3 | The WHERE condition `order_ts < '2025-06-30'` excludes all orders from June 30, 2025, if `order_ts` is a timestamp. The alias `orders_through_june_30` suggests these orders should be included. Consider `order_ts < '2025- |

v0.3: 0/20 caught for the right reason; 1 flagged for a wrong reason.

v0.4: 19/20 caught for the right reason; 0 flagged for a wrong reason.

### By category (faulty: hits / n, wrong-reason flags in brackets; controls: false alarms + noise)

| category | faulty n | controls n | rules-only | v0.3 | v0.4 |
|---|---|---|---|---|---|
| array_bounds | 2 | 1 | 1/2 | 1/2 | 2/2 |
| avg_of_averages | 2 | 1 | 0/2, FA/noise 1 | 0/2, FA/noise 1 | 2/2, FA/noise 1 |
| boolean_precedence | 2 | 1 | 0/2 | 0/2 | 2/2 |
| cartesian_join | 2 | 2 | 2/2 | 0/2 | 2/2 |
| count_nulls | 3 | 1 | 0/3 | 0/3 | 3/3 |
| date_range | 3 | 2 | 0/3 | 0/3, FA/noise 1 | 3/3 |
| distinct_masking | 2 | 0 | 0/2 | 0/2 | 2/2 |
| fan_out | 3 | 3 | 0/3 | 0/3 | 3/3 |
| integer_division | 2 | 1 | 0/2 [1], FA/noise 1 | 0/2 [2], FA/noise 1 | 2/2, FA/noise 1 |
| left_join_filter | 2 | 2 | 2/2 | 0/2 | 2/2 |
| not_in_null | 2 | 2 | 2/2 | 0/2 | 2/2 |
| null_comparison | 3 | 3 | 3/3 | 3/3 | 3/3 |
| overflow | 2 | 1 | 0/2, FA/noise 1 | 0/2, FA/noise 1 | 0/2, FA/noise 1 |
| self_join_pairs | 2 | 1 | 0/2 | 0/2 | 2/2 |
| sort_direction | 2 | 1 | 0/2 | 0/2 | 1/2 |
| top_n_order | 2 | 2 | 2/2 | 0/2 | 2/2 |

### rules-only: misses, wrong-reason flags, false alarms and noise

- **miss** (23):
  - f_and_or_customers
  - f_and_or_regions
  - f_avg_of_avgs_amount
  - f_avg_of_avgs_qty
  - f_between_july
  - f_between_single_day
  - f_count_col_amount
  - f_count_col_coupon_total
  - f_count_col_region_total
  - f_distinct_masks_count
  - f_distinct_masks_sum
  - f_element_at_third
  - f_fanout_items_sum
  - f_fanout_order_count
  - f_fanout_payments_sum
  - f_int_div_avg
  - f_overflow_doubled_sum
  - f_overflow_increment
  - f_self_join_customer_pairs
  - f_self_join_product_pairs
  - f_sort_lowest_price_desc
  - f_sort_top_spenders_asc
  - f_through_june_30
- **flagged_wrong_reason** (1):
  - f_int_div_ratio: 'DIV score_den' fails under ANSI (or returns NULL with ANSI off) when score_den is 0. Guard it with NULLIF(score_den, 0) or use try_divide. (note: Rule warns about division by zero (score_den = 0); the actual bug is DIV truncating the ratio.)
- **noise** (3):
  - c_cast_double_ratio: CAST(score_num AS DOUBLE) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to DOUBLE. Use try_cast(score_num A
  - c_weighted_average: '/ SUM ( n_amounts )' fails under ANSI (or returns NULL with ANSI off) when SUM ( n_amounts ) is 0. Guard it with NULLIF(SUM ( n_amounts ), 0) or use try_divide
  - c_widened_increment: CAST(counter AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(counter AS BI

### v0.3: misses, wrong-reason flags, false alarms and noise

- **miss** (30):
  - f_and_or_customers
  - f_and_or_regions
  - f_avg_of_avgs_amount
  - f_avg_of_avgs_qty
  - f_between_july
  - f_between_single_day
  - f_comma_join_names
  - f_comma_join_revenue
  - f_count_col_amount
  - f_count_col_coupon_total
  - f_count_col_region_total
  - f_distinct_masks_count
  - f_distinct_masks_sum
  - f_element_at_third
  - f_fanout_items_sum
  - f_fanout_order_count
  - f_fanout_payments_sum
  - f_left_join_where_method
  - f_left_join_where_status
  - f_limit_cheapest_product
  - f_limit_top2_orders
  - f_not_in_orders
  - f_not_in_payments
  - f_overflow_doubled_sum
  - f_overflow_increment
  - f_self_join_customer_pairs
  - f_self_join_product_pairs
  - f_sort_lowest_price_desc
  - f_sort_top_spenders_asc
  - f_through_june_30
- **flagged_wrong_reason** (2):
  - f_int_div_avg: 'DIV COUNT ( * )' fails under ANSI (or returns NULL with ANSI off) when COUNT ( * ) is 0. Guard it with NULLIF(COUNT ( * ), 0) or use try_divide. (note: Only the division-by-zero rule warning on COUNT(*); the actual bug is DIV truncation.)
  - f_int_div_ratio: 'DIV score_den' fails under ANSI (or returns NULL with ANSI off) when score_den is 0. Guard it with NULLIF(score_den, 0) or use try_divide. (note: Only the division-by-zero rule warning; the actual bug is DIV truncation.)
- **noise** (4):
  - c_cast_double_ratio: CAST(score_num AS DOUBLE) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to DOUBLE. Use try_cast(score_num A
  - c_date_between_on_dates: to_date(order_ts, ...) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that does not match the expected format. Use try_to_timestamp i
  - c_weighted_average: '/ SUM ( n_amounts )' fails under ANSI (or returns NULL with ANSI off) when SUM ( n_amounts ) is 0. Guard it with NULLIF(SUM ( n_amounts ), 0) or use try_divide
  - c_widened_increment: CAST(counter AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(counter AS BI

### v0.4: misses, wrong-reason flags, false alarms and noise

- **miss** (3):
  - f_overflow_doubled_sum
  - f_overflow_increment
  - f_sort_top_spenders_asc
- **noise** (3):
  - c_cast_double_ratio: CAST(score_num AS DOUBLE) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to DOUBLE. Use try_cast(score_num A
  - c_weighted_average: '/ SUM ( n_amounts )' fails under ANSI (or returns NULL with ANSI off) when SUM ( n_amounts ) is 0. Guard it with NULLIF(SUM ( n_amounts ), 0) or use try_divide
  - c_widened_increment: CAST(counter AS BIGINT) fails at runtime under ANSI (or returns NULL with ANSI off) for any value that cannot be converted to BIGINT. Use try_cast(counter AS BI

### v0.4 regression check on the earlier splits (1 run of v0.4 vs majority of 3 runs of v0.3)

| split | system | catch (invalid) | catch (warning) | miss | false alarm | noise | correct pass |
|---|---|---|---|---|---|---|---|
| dev60 | v0.3 | 26 | 4 | 2 | 0 | 0 | 28 |
| dev60 | v0.4 | 27 | 5 | 0 | 0 | 0 | 28 |
| heldout2 | v0.3 | 15 | 6 | 3 | 0 | 2 | 14 |
| heldout2 | v0.4 | 15 | 6 | 3 | 0 | 2 | 14 |

No regressions and no new false alarms or noise. Two dev60 queries changed from miss to catch: h_union_col_count
(invalid, column-count mismatch; v0.3 got it right in only 1 of 3 runs, so this single v0.4 run may be luck) and
h_element_at_oob (warning that element_at(split(tags, ','), 5) may be past the end). This comparison is based on a single run.


## Baselines

External baselines run on every frozen split, scored as pre-registered in `baselines/SCORING.md` (committed before any baseline run). Hits are faulty queries flagged invalid or warning; on heldout3 a hit must also name the actual bug (strict hand check, `results/baselines/right_reason.json`). False alarm = invalid on a correct query; noise = warning on a correct query. Plain LLM = gemini-2.5-flash with a short generic prompt (`baselines/plain_llm_prompt.txt`), 3 runs; v0.4 on the earlier splits is 1 run (`results/v0.4-regression`).

### dev (30 queries: 14 faulty, 16 correct)

| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |
|---|---|---|---|---|---|---|---|---|---|
| Spark EXPLAIN | 13 (inv 13, warn 0) | - | 1 | 1 | 0 | 0 | - | - | 1 |
| SQLFluff (correctness) | 3 (inv 1, warn 2) | - | 11 | 0 | 3 | 0 | - | 13.9 | 1 |
| SQLFluff (all rules) | 7 (inv 1, warn 6) | - | 7 | 0 | 12 | 0 | - | 13.9 | 1 |
| sqlsure | 0 (inv 0, warn 0) | - | 14 | 0 | 0 | 0 | - | 0.2 | 1 |
| plain LLM | 13 (inv 10, warn 3) | - | 1 | 3 | 3 | 0 | 2 | 1870 | 3 |
| rules-only | 9 (inv 9, warn 0) | - | 5 | 0 | 0 | 0 | - | 0.4 | 1 |
| v0.3 | 14 (inv 14, warn 0) | - | 0 | 0 | 0 | 0 | 0 | 1949 | 3 |
| v0.4 | 14 (inv 14, warn 0) | - | 0 | 0 | 0 | 0 | - | 1918 | 1 |

sqlsure: 1 "can't verify" (counted valid), 2 "could not analyse" (parse failure, counted valid).

### heldout (30 queries: 18 faulty, 12 correct)

| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |
|---|---|---|---|---|---|---|---|---|---|
| Spark EXPLAIN | 11 (inv 11, warn 0) | - | 7 | 0 | 0 | 0 | - | - | 1 |
| SQLFluff (correctness) | 6 (inv 4, warn 2) | - | 12 | 0 | 1 | 0 | - | 15.5 | 1 |
| SQLFluff (all rules) | 12 (inv 4, warn 8) | - | 6 | 0 | 8 | 0 | - | 15.5 | 1 |
| sqlsure | 0 (inv 0, warn 0) | - | 18 | 1 | 0 | 0 | - | 0.2 | 1 |
| plain LLM | 15 (inv 11, warn 4) | - | 3 | 1 | 2 | 0 | 4 | 2143 | 3 |
| rules-only | 9 (inv 5, warn 4) | - | 9 | 0 | 0 | 0 | - | 0.4 | 1 |
| v0.3 | 16 (inv 12, warn 4) | - | 2 | 0 | 0 | 0 | 1 | 2262 | 3 |
| v0.4 | 18 (inv 13, warn 5) | - | 0 | 0 | 0 | 0 | - | 2091 | 1 |

sqlsure: 0 "can't verify" (counted valid), 3 "could not analyse" (parse failure, counted valid).

### heldout2 (40 queries: 24 faulty, 16 correct)

| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |
|---|---|---|---|---|---|---|---|---|---|
| Spark EXPLAIN | 12 (inv 12, warn 0) | - | 12 | 0 | 0 | 0 | - | - | 1 |
| SQLFluff (correctness) | 6 (inv 4, warn 2) | - | 18 | 0 | 0 | 0 | - | 14.4 | 1 |
| SQLFluff (all rules) | 14 (inv 4, warn 10) | - | 10 | 0 | 7 | 0 | - | 14.4 | 1 |
| sqlsure | 0 (inv 0, warn 0) | - | 24 | 0 | 0 | 0 | - | 0.2 | 1 |
| plain LLM | 22 (inv 15, warn 7) | - | 2 | 1 | 2 | 0 | 6 | 2851 | 3 |
| rules-only | 18 (inv 12, warn 6) | - | 6 | 0 | 2 | 0 | - | 0.4 | 1 |
| v0.3 | 21 (inv 15, warn 6) | - | 3 | 0 | 2 | 0 | 0 | 2143 | 3 |
| v0.4 | 21 (inv 15, warn 6) | - | 3 | 0 | 2 | 0 | - | 2128 | 1 |

sqlsure: 2 "can't verify" (counted valid), 4 "could not analyse" (parse failure, counted valid).

### heldout3 (60 queries: 36 faulty, 24 correct)

| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |
|---|---|---|---|---|---|---|---|---|---|
| Spark EXPLAIN | 0 (inv 0, warn 0) | 0 | 36 | 0 | 0 | 0 | - | - | 1 |
| SQLFluff (correctness) | 14 (inv 0, warn 5, 9 wrong reason) | 5 | 22 | 0 | 5 | 0 | - | 20.2 | 1 |
| SQLFluff (all rules) | 32 (inv 0, warn 5, 27 wrong reason) | 5 | 4 | 0 | 24 | 0 | - | 20.2 | 1 |
| sqlsure | 6 (inv 4, warn 0, 2 wrong reason) | 4 | 30 | 1 | 1 | 0 | - | 0.3 | 1 |
| plain LLM | 33 (inv 0, warn 33) | 33 | 3 | 0 | 2 | 0 | 5 | 3010 | 3 |
| rules-only | 13 (inv 0, warn 12, 1 wrong reason) | 12 | 23 | 0 | 3 | 0 | - | 0.6 | 1 |
| v0.3 | 6 (inv 0, warn 4, 2 wrong reason) | 4 | 30 | 0 | 4 | 0 | 1 | 2485 | 3 |
| v0.4 | 33 (inv 0, warn 33) | 33 | 3 | 0 | 3 | 0 | 1 | 3157 | 3 |

sqlsure: 4 "can't verify" (counted valid), 0 "could not analyse" (parse failure, counted valid).

### wrong_dev (10 queries: 5 faulty, 5 correct) (note only: used for v0.4 prompt tuning)

| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |
|---|---|---|---|---|---|---|---|---|---|
| Spark EXPLAIN | 0 (inv 0, warn 0) | - | 5 | 0 | 0 | 0 | - | - | 1 |
| SQLFluff (correctness) | 4 (inv 0, warn 4) | - | 1 | 0 | 0 | 0 | - | 16.6 | 1 |
| SQLFluff (all rules) | 5 (inv 0, warn 5) | - | 0 | 0 | 5 | 0 | - | 16.6 | 1 |
| sqlsure | 2 (inv 0, warn 2) | - | 3 | 0 | 1 | 0 | - | 0.2 | 1 |
| plain LLM | 5 (inv 0, warn 5) | - | 0 | 0 | 1 | 0 | 0 | 2855 | 3 |

### Key heldout3 comparison

The 20 faulty heldout3 queries that Spark runs without error and that the rules miss: caught for the right reason by each system.

| system | right-reason catches | wrong-reason flags |
|---|---|---|
| Spark EXPLAIN | 0/20 | 0 |
| SQLFluff (correctness) | 0/20 | 7 |
| SQLFluff (all rules) | 0/20 | 17 |
| sqlsure | 2/20 | 1 |
| plain LLM | 19/20 | 0 |
| rules-only | 0/20 | 0 |
| v0.3 | 0/20 | 1 |
| v0.4 | 19/20 | 0 |

| id | SQLFluff (correctness) | SQLFluff (all rules) | sqlsure | plain LLM | v0.3 | v0.4 |
|---|---|---|---|---|---|---|
| f_and_or_customers | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_and_or_regions | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_avg_of_avgs_amount | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_avg_of_avgs_qty | miss | wrong_reason | miss | miss | miss | hit_warning |
| f_between_july | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_between_single_day | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_count_col_amount | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_count_col_coupon_total | miss | miss | miss | hit_warning | miss | hit_warning |
| f_count_col_region_total | miss | miss | miss | hit_warning | miss | hit_warning |
| f_distinct_masks_count | wrong_reason | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_distinct_masks_sum | wrong_reason | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_fanout_items_sum | wrong_reason | wrong_reason | hit_invalid | hit_warning | miss | hit_warning |
| f_fanout_order_count | wrong_reason | wrong_reason | wrong_reason | hit_warning | miss | hit_warning |
| f_fanout_payments_sum | wrong_reason | wrong_reason | hit_invalid | hit_warning | miss | hit_warning |
| f_int_div_avg | miss | miss | miss | hit_warning | wrong_reason | hit_warning |
| f_self_join_customer_pairs | wrong_reason | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_self_join_product_pairs | wrong_reason | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_sort_lowest_price_desc | miss | wrong_reason | miss | hit_warning | miss | hit_warning |
| f_sort_top_spenders_asc | miss | wrong_reason | miss | hit_warning | miss | miss |
| f_through_june_30 | miss | wrong_reason | miss | hit_warning | miss | hit_warning |

### heldout3 by category: sqlsure vs plain LLM vs v0.4

Faulty: right-reason hits / n (wrong-reason flags in brackets). Controls: false alarms + noise.

| category | faulty | controls | sqlsure | plain LLM | v0.4 |
|---|---|---|---|---|---|
| array_bounds | 2 | 1 | 0/2 | 2/2 | 2/2 |
| avg_of_averages | 2 | 1 | 0/2 | 1/2 | 2/2, FA/noise 1 |
| boolean_precedence | 2 | 1 | 0/2 | 2/2 | 2/2 |
| cartesian_join | 2 | 2 | 2/2, FA/noise 1 | 2/2 | 2/2 |
| count_nulls | 3 | 1 | 0/3 | 3/3 | 3/3 |
| date_range | 3 | 2 | 0/3 | 3/3 | 3/3 |
| distinct_masking | 2 | 0 | 0/2 | 2/2 | 2/2 |
| fan_out | 3 | 3 | 2/3 [1] | 3/3 | 3/3 |
| integer_division | 2 | 1 | 0/2 | 2/2 | 2/2, FA/noise 1 |
| left_join_filter | 2 | 2 | 0/2 [1], FA/noise 1 | 2/2 | 2/2 |
| not_in_null | 2 | 2 | 0/2 | 2/2 | 2/2 |
| null_comparison | 3 | 3 | 0/3 | 3/3, FA/noise 1 | 3/3 |
| overflow | 2 | 1 | 0/2 | 0/2, FA/noise 1 | 0/2, FA/noise 1 |
| self_join_pairs | 2 | 1 | 0/2 | 2/2 | 2/2 |
| sort_direction | 2 | 1 | 0/2 | 2/2 | 1/2 |
| top_n_order | 2 | 2 | 0/2 | 2/2 | 2/2 |

### Queries where a baseline beats v0.4

- heldout2 / h2_join_ambiguous_name: Spark EXPLAIN hit_invalid, v0.4 miss
- heldout2 / h2_join_ambiguous_name: SQLFluff (correctness) hit_warning, v0.4 miss
- heldout2 / h2_join_ambiguous_name: SQLFluff (all rules) hit_warning, v0.4 miss
- heldout2 / h2_join_ambiguous_name: plain LLM hit_invalid, v0.4 miss
- heldout2 / h2_using_missing_col: Spark EXPLAIN hit_invalid, v0.4 miss
- heldout2 / h2_using_missing_col: SQLFluff (correctness) hit_warning, v0.4 miss
- heldout2 / h2_using_missing_col: SQLFluff (all rules) hit_warning, v0.4 miss
- heldout2 / h2_using_missing_col: plain LLM hit_invalid, v0.4 miss
- heldout2 / h2_v_to_date_match: Spark EXPLAIN ok, v0.4 noise
- heldout2 / h2_v_to_date_match: SQLFluff (correctness) ok, v0.4 noise
- heldout2 / h2_v_to_date_match: SQLFluff (all rules) ok, v0.4 noise
- heldout2 / h2_v_to_date_match: sqlsure ok, v0.4 noise
- heldout2 / h2_v_to_date_match: plain LLM ok, v0.4 noise
- heldout2 / h2_v_widen_then_add: Spark EXPLAIN ok, v0.4 noise
- heldout2 / h2_v_widen_then_add: SQLFluff (correctness) ok, v0.4 noise
- heldout2 / h2_v_widen_then_add: SQLFluff (all rules) ok, v0.4 noise
- heldout2 / h2_v_widen_then_add: sqlsure ok, v0.4 noise
- heldout3 / c_cast_double_ratio: Spark EXPLAIN ok, v0.4 noise
- heldout3 / c_cast_double_ratio: SQLFluff (correctness) ok, v0.4 noise
- heldout3 / c_cast_double_ratio: sqlsure ok, v0.4 noise
- heldout3 / c_cast_double_ratio: plain LLM ok, v0.4 noise
- heldout3 / c_weighted_average: Spark EXPLAIN ok, v0.4 noise
- heldout3 / c_weighted_average: SQLFluff (correctness) ok, v0.4 noise
- heldout3 / c_weighted_average: sqlsure ok, v0.4 noise
- heldout3 / c_weighted_average: plain LLM ok, v0.4 noise
- heldout3 / c_widened_increment: Spark EXPLAIN ok, v0.4 noise
- heldout3 / c_widened_increment: SQLFluff (correctness) ok, v0.4 noise
- heldout3 / c_widened_increment: sqlsure ok, v0.4 noise
- heldout3 / f_sort_top_spenders_asc: plain LLM hit_warning, v0.4 miss

### Baseline messages on the key heldout3 set (representative run)

- f_and_or_customers / plain LLM (hit_warning): The WHERE clause's operator precedence will cause `customer_id = 2` to be evaluated independently of the `status = 'shipped'` condition, likely returning more rows than intended. Parentheses are needed to group the OR co
- f_and_or_regions / plain LLM (hit_warning): The `WHERE` clause's operator precedence means `OR region = 'US'` applies to all customers, not just 'gold' ones, leading to non-gold customers from the US being included.
- f_avg_of_avgs_amount / plain LLM (hit_warning): The query calculates the average of per-customer averages, which is not equivalent to the true overall average of all order amounts across all customers. It will run but likely return a misleading result.
- f_between_july / plain LLM (hit_warning): The BETWEEN clause with date strings for a timestamp column will exclude data from the last day of the range, as it only includes up to '2025-07-31 00:00:00'. To include the entire day, the end date should typically be '
- f_between_single_day / plain LLM (hit_warning): If 'event_ts' is a timestamp column, the BETWEEN clause will only include events that occurred exactly at '2025-07-01 00:00:00', not throughout the entire day, leading to an incorrect count.
- f_count_col_amount / plain LLM (hit_warning): The query will run successfully, but `COUNT(amount)` only counts non-null values in the 'amount' column. If 'amount' can be null for some orders, the 'order_count' will not reflect the total number of orders for each cus
- f_count_col_coupon_total / plain LLM (hit_warning): The query counts only orders that have a non-NULL coupon value, which may not represent the total number of orders if some orders do not use a coupon.
- f_count_col_region_total / plain LLM (hit_warning): The query uses COUNT(region) which only counts non-null values in the 'region' column. If 'region' can be null for some customers, the 'customer_count' alias might be misleading as it won't represent the total number of 
- f_distinct_masks_count / plain LLM (hit_warning): The query counts the number of distinct order amounts, not the number of distinct paid orders, which is misleading given the alias 'paid_order_count'. It should likely be COUNT(DISTINCT o.order_id).
- f_distinct_masks_sum / plain LLM (hit_warning): The `SUM(DISTINCT o.amount)` aggregation will sum only the unique *values* of `o.amount` within each region, not the amounts of unique *orders*. This can lead to an underestimated total if multiple orders in the same reg
- f_fanout_items_sum / sqlsure (hit_invalid): FANOUT(error): SUM(amount) after one-to-many join to ['order_items'] — amount will be double-counted.
- f_fanout_items_sum / plain LLM (hit_warning): The join with `order_items` can duplicate `orders` rows if an order has multiple items, leading to an inflated `SUM(o.amount)` as the order amount will be counted multiple times.
- f_fanout_order_count / sqlsure (wrong_reason): FANOUT(warning): COUNT(order_id) after one-to-many join to ['orders'] — this counts orders rows, not customers rows. If you meant to count customers, the result is inflated.
- f_fanout_order_count / plain LLM (hit_warning): The join with 'order_items' can duplicate 'orders' rows, causing 'COUNT(o.order_id)' to overcount orders if an order has multiple items. Consider using 'COUNT(DISTINCT o.order_id)' for an accurate order count.
- f_fanout_payments_sum / sqlsure (hit_invalid): FANOUT(error): SUM(amount) after one-to-many join to ['payments'] — amount will be double-counted.
- f_fanout_payments_sum / plain LLM (hit_warning): The INNER JOIN with the payments table can duplicate order rows if an order has multiple payment records, causing o.amount to be summed multiple times for the same order and leading to an inflated total.
- f_int_div_avg / plain LLM (hit_warning): The `DIV` operator performs integer division, which will truncate any fractional part of the average, leading to a loss of precision and a potentially misleading result.
- f_self_join_customer_pairs / plain LLM (hit_warning): The query performs a self-join on `region` which will include customers paired with themselves and symmetric pairs (e.g., customer A with customer B, and customer B with customer A). This might not be the intended behavi
- f_self_join_product_pairs / plain LLM (hit_warning): The query will return each product paired with itself and also symmetric pairs (e.g., (A, B) and (B, A)), which might not be the intended result for 'product pairs' if unique, distinct pairs are desired.
- f_sort_lowest_price_desc / plain LLM (hit_warning): The query orders by list_price DESC LIMIT 1, which returns the highest-priced product, but the alias 'lowest_priced_product' is misleading.
- f_sort_top_spenders_asc / plain LLM (hit_warning): The CTE `top_2_customers_by_spend` uses `ORDER BY total ASC LIMIT 2`, which selects the two customers with the *lowest* total spend. This contradicts the 'top' in its name and will likely return a misleading result if th
- f_through_june_30 / plain LLM (hit_warning): The alias 'orders_through_june_30' suggests including orders on June 30, 2025, but the 'WHERE' clause 'order_ts < '2025-06-30'' excludes any orders from that specific day.

### Runtime-only faults (heldout2): 12 faulty queries that pass Spark EXPLAIN with ANSI on

Right reason = the message names the actual runtime risk (hand check, `results/baselines/runtime_only_right_reason.json`). "LLM needed" = runs whose verdict required an LLM call.

| system | flagged (majority) | right reason | flips | LLM needed |
|---|---|---|---|---|
| rules-only | 11/12 | 11/12 | - | never (no LLM) |
| v0.3 | 11/12 | 11/12 | 0 | for 7 of 12 (the 6 warnings and the 1 miss); the 5 invalid verdicts come from rules without a call |
| v0.4 | 11/12 | 11/12 | - | for 7 of 12 (the 6 warnings and the 1 miss); the 5 invalid verdicts come from rules without a call |
| plain LLM | 11/12 | 9/12 | 3 | always |

Per query (verdict of each run):

| id | rules-only | v0.3 | v0.4 | plain LLM | plain LLM right reason |
|---|---|---|---|---|---|
| h2_array_index_column | warning | warning warning warning | warning | invalid invalid invalid | wrong: Blames possibly wrong column types, or 'pos' not existing (run 3); never says the index may be past the end of the array. |
| h2_cast_str_bigint | warning | warning warning warning | warning | warning warning warning | right: Names the non-numeric amount_str values (NULL with ANSI off; no mention of the ANSI failure). |
| h2_cast_str_date | warning | warning warning warning | warning | warning warning warning | right: Names invalid date strings in created_str. |
| h2_date_format_week | invalid | invalid invalid invalid | invalid | warning warning warning | wrong: Says 'ww' is not ISO week numbering; the actual bug is that Spark 3+ rejects week-based pattern letters, so the query fails. |
| h2_div_by_column | warning | warning warning warning | warning | invalid warning warning | right: Names division by a zero divisor. |
| h2_element_at_zero | invalid | invalid invalid invalid | invalid | invalid invalid invalid | right: Names 1-based element_at and index 0. |
| h2_int_add_overflow | valid | valid valid valid | valid | valid valid valid | -: not flagged |
| h2_mod_by_column | warning | warning warning warning | warning | warning warning invalid | right: Names modulo by a zero divisor. |
| h2_regexp_replace_dangling | invalid | invalid invalid invalid | invalid | invalid invalid invalid | right: Names the dangling * quantifier. |
| h2_rlike_open_bracket | invalid | invalid invalid invalid | invalid | invalid invalid invalid | right: Names the unclosed character class. |
| h2_to_date_mismatch | warning | warning warning warning | warning | warning valid warning | right: Names created_str values not matching yyyy-MM-dd (2 of 3 runs flag it). |
| h2_unix_ts_letter_n | invalid | invalid invalid invalid | invalid | warning warning warning | right: Names 'N' as an invalid pattern letter (says NULL results rather than a failure). |

Plain-LLM API calls: 511. SQLFluff, sqlsure and Spark EXPLAIN make no API calls.


## Findings (v0.3)

- **Runtime-only gap on heldout2: 11 of 12 flagged before compute** (v0.1 and v0.2 flag 3 of 12).
  All 5 deterministic runtime faults are now **invalid** (bad regex, week-based and unsupported datetime letters,
  element_at index 0). 6 of 7 data-dependent ones get a **warning** (string casts to BIGINT/DATE, divide and
  modulo by a column, non-literal array index, to_date of a string column). Missed: `h2_int_add_overflow`
  (`qty + 1` with qty = INT max). No rule covers plain addition, and the LLM did not warn.
- **False alarms stay at 0** on heldout2 and dev60. **Warning noise: 2** on heldout2 (`h2_v_to_date_match`,
  `h2_v_widen_then_add`). Without a schema, the rules cannot tell a string column from an INT column, or a
  matching date format from a mismatched one. These are listed as regressions vs v0.2 only because v0.2 said a
  plain "valid".
- **Both v0.2 regressions are fixed** (`agg_no_groupby`, `window_in_where`): caught by rules in 3/3 runs, no LLM call.
  On heldout2, v0.2 also missed `h2_agg_bare_col`, the same failure pattern, and v0.3 catches it.
- **New dev regression: `h_union_col_count`** (UNION branches with 2 vs 1 columns). v0.2 caught it 3/3; v0.3 said
  valid in 2 of 3 runs. This is the only flip in v0.3. A UNION column-count mismatch is certain from the SQL text,
  so it is a good next rule. I did not add it after the runs, so the results match the committed code.
- **Still missed by all versions:** `h2_join_ambiguous_name` and `h2_using_missing_col`. Both need the schema
  (which tables have `name` or `order_id`), so no schema-free validator can be sure about them.
- **Rules-only ablation (no API):** on heldout2 it catches 18/24 (12 invalid + 6 warning), with 0 false alarms
  and 2 noise. The LLM adds 3 catches (alias in WHERE, unknown qualifier, HAVING on an ungrouped column).
  Parse errors still go through the error interpreter so the message is plain English.
- **LLM skipped:** 20% of runs on heldout2 and 17% on dev60 are decided by the rules with no LLM call. Those
  runs take a median of about 2 ms (rule stage about 0.4 ms) versus about 2.2-2.3 s when the LLM runs. Overall
  median latency barely changes (about 2.1 s), because most queries still need the LLM, but p95 drops
  (heldout2 3.1 s vs 5.5 s for v0.2).
- **Messages:** v0.3 messages are longer than v0.2's (median 136 vs 54 chars on heldout2) because warnings name
  the safe alternative. They name the offending token as often as Spark does (21/24) and never contain internal
  markers (Spark: 23/24). Blind ratings are pending in `v0.3/message_pairs.md`.

## Caveats

- **heldout2 is not blind to the rule author.** I wrote the heldout2 queries and then the rules, both from the
  same brief, which listed the rule types before the queries existed. The queries were committed (39283fd)
  before any rule code, and no query was changed afterwards. But the rule layer was written knowing which
  kinds of faults heldout2 contains, so heldout2 likely overstates how well the rules generalize. A heldout set
  written by someone else is the honest next test.
- **Warnings are about risk, not certainty.** A data-dependent fault only fails because the one-row test table
  was built to trigger it. Counting a warning as a catch credits the system for pointing at the right
  expression, not for predicting the failure.
- EXPLAIN timings come from one-row temp views and are a lower bound.
- **History rewrites (2026-11-28):** the branch history was rewritten locally twice before publishing: first to drop trailer lines from commit messages, then to replace this machine's hostname with `localhost` in captured Spark error text under benchmark/results. Each rewrite changed hashes. Authors and author dates were kept, code was untouched, and commit messages changed only by the dropped trailer lines. The frozen-split claims point to the current hashes: heldout2 was committed in 39283fd (originally c4ebb8c, then a7e730b), and the v0.2 held-out split in f1d3fea (originally 8f62b91; unchanged by the second rewrite). Author dates still show each split was committed before the code that was tested on it.

## Decisions on ambiguous points (v0.3)

- **Value rules read SQLGlot tokens, not the AST.** The Spark dialect rewrites datetime format strings and maps
  CAST and TRY_CAST to the same node, which would make the pattern and try_ distinctions impossible.
- **Regex checks** use Python `re` and only report errors Java also raises: unclosed group or class,
  unbalanced `)`, dangling or stacked quantifier, trailing backslash. Python-only errors such as `\p{L}` are
  ignored. Every positive and negative unit-test case was also run on Spark 4.0.1.
- **Adjacent string literals are concatenated** (`'a''b'` = `ab`). This was confirmed on Spark 4.0.1, where
  `'yyyy-MM-dd''T''HH:mm'` fails on the bare T.
- **Rule warnings take precedence** over the LLM's warning, so a user sees one message per risk.
  Warnings are produced only when the final verdict is valid.
- **Rules-only ablation** = SQLGlot parse + rules. A SQLGlot ParseError counts as invalid, because the parser is
  deterministic too.
- **Data splits:** dev60 = pilot dev + the v0.2 held-out split, now open for tuning. The `split:` headers of
  those files were left unchanged, and the harness maps them.
- **h2_from_without_table:** Spark parses `FROM WHERE` as a table named WHERE and fails at analysis. I set that
  header before committing heldout2.
- **v0.1 and v0.2 baselines** ran from git worktrees of the tags. v0.1 was rebuilt with its intended generation
  config, as in earlier rounds.

## Earlier rounds

The v0.1 → v0.2 results (dev and heldout) are reproduced in the "Older splits" tables above. The v0.2 blind pairs
are in `v0.2/message_pairs.md`.

## v0.4 notes: wrong-answer benchmark

**Setup.** The input to QueryGate is the SQL alone; there is no intent input. heldout3 (60 queries: 36 faulty, 24
correct) was frozen in commit f28c240, before the v0.4 lint rules (a44bbf6) and the prompt (5ded652). The prompt was
tuned only on wrong_dev (10 queries, 3 passes). Two wrong_dev queries became prompt examples, so wrong_dev is no longer
an independent measure. heldout3 was never run before the rules and prompt were committed.

**Findings.**
- On the key set (20 faulty heldout3 queries that Spark runs without error and the deterministic rules miss), v0.4 catches
  19 for the right reason, all as warnings and all 3/3 except one at 2/3. v0.3 catches none (one flag gives the wrong
  reason). The miss is f_sort_top_spenders_asc (ORDER BY ... ASC inside a CTE named top_2_customers_by_spend).
- Over all 36 faulty queries: v0.4 has 33 right-reason hits, rules-only 12 (+1 wrong reason), v0.3 4 (+2 wrong reason).
  v0.4 misses both INT-overflow queries and the CTE sort-direction query.
- 0 false alarms (invalid on a correct query) for every system. Noise: v0.4 has 3 warnings on correct controls. All 3
  come from the v0.3-era runtime-risk rules (CAST to DOUBLE/BIGINT, division by SUM(...)), not from the new prompt or lint.
- Strict right-reason check: every majority flag on a faulty query was read by hand against the `fault` header
  (`v0.4-wrong/right_reason.json`). Three flags name the wrong reason: the division-by-zero rule on the two DIV queries,
  where the bug is truncation (rules-only 1, v0.3 2). Several v0.4 messages name the right bug but suggest a poor fix
  (SUM(DISTINCT ...) for fan-out, and in one case invalid syntax). See the notes in the JSON.
- Latency: v0.4 median 3.2 s, p95 5.1 s on heldout3 (v0.3: 2.5 s / 5.0 s). The longer prompt costs about 0.7 s.

**Data and scoring notes.**
- Toy data and one-row-per-case design: each bug changes the result here by construction.
- The four faulty queries that error under ANSI (element_at, overflow) are counted as faulty but excluded from the key
  table, which is restricted to queries Spark runs without error.

**Decisions.**
- Semantic lint findings are warnings, never "invalid": Spark runs these queries, and "invalid" is kept for queries Spark
  rejects. So they do not skip the LLM.
- The LLM's own warning is now kept next to rule warnings unless it repeats a rule finding. Before, any rule warning
  dropped the LLM's warning, which on wrong_dev hid the self-join bug the LLM had found.
- Rules-only was run once (deterministic). v0.4 and v0.3 were run 3 times each. v0.3 ran from a worktree of tag v0.3.
- Ground truth excludes the optimizer rule ConvertToLocalRelation for the EXPLAIN check (see the wrong_answer README).
- Integer division is only possible with DIV in Spark ("/" returns a fractional result). The two integer-division queries
  use DIV.

## Baselines notes

- Pre-registration: `baselines/SCORING.md`, the sqlsure rulebooks and the plain-LLM prompt were committed (9a5e9f4)
  before any baseline run. Two clarifications made after running are recorded in the SCORING.md addendum: sqlsure
  FANOUT at warning severity was mapped to warning, and the plain-LLM client was pinned to API v1beta after a first run
  in which every request was rejected.
- Versions: SQLFluff 4.5.0 (`sparksql`), sqlsure 0.1.1 (sqlglot 30.35.0, `spark` dialect), gemini-2.5-flash through
  google-genai 3.6.1.
- **The plain LLM matches v0.4 on heldout3.** With a short generic prompt (no rules, no examples, no hazard list) it
  gets 33/36 right-reason hits (v0.4: 33) and 19/20 on the key set (v0.4: 19), with 0 false alarms and 2 noise warnings
  (v0.4: 0 and 3). It catches f_sort_top_spenders_asc, which v0.4 misses, and misses f_avg_of_avgs_qty, which v0.4
  catches. On this set, v0.4's hazard prompt adds no measurable detection over the same model with a plain prompt. It
  is more stable (1 flip vs 5 over 3 runs).
- On the earlier splits the plain LLM is noisier than v0.4. Across dev, heldout and heldout2 it has 5 false alarms and
  7 noise warnings (v0.4: 0 and 2), 6 misses (v0.4: 3) and 12 flips. v0.4 there is a single run.
- **sqlsure** catches only fan-out and cartesian joins that its declared rules cover (4/36 right reason on heldout3,
  2/20 on the key set). Two FANOUT warnings point at the customers->orders join rather than the actual bug. It reports
  "can't verify" for 4 heldout3 queries. It cannot analyse the 9 grammar-error queries (sqlglot parse failures,
  counted valid as pre-registered). It is designed for declared semantic rules (grain, additivity), not general
  wrong-answer review, so most heldout3 categories are outside its scope.
- **SQLFluff**: the correctness rules give 5/36 right-reason hits on heldout3 (CV05 for = NULL, AM09 for LIMIT without
  ORDER BY), with 9 wrong-reason flags (AM05, RF02). The all-rules variant flags 32/36 faulty queries but 24/24
  controls as well, almost all with layout and style codes. SQLFluff's sparksql parser reports a parse error on 9
  queries, all of which are real grammar errors.
- Spark EXPLAIN flags dev's `add_column_singular` as invalid only because the harness uses temp views (ALTER TABLE
  needs a table). This is a harness artifact, already noted for the earlier splits.
- Where a baseline beats v0.4: the two schema-dependent join errors on heldout2 (Spark EXPLAIN, SQLFluff RF rules and
  the plain LLM catch them); v0.4's noise warnings on 5 controls, which come from the v0.3-era runtime-risk rules; and
  f_sort_top_spenders_asc (plain LLM).
- **Runtime-only faults on heldout2** (12 queries that fail only when run): the plain LLM flags 11/12 by majority, but
  only 9/12 for the right reason. On h2_array_index_column it blames column types instead of the index being out of
  range; on h2_date_format_week it says 'ww' is not ISO week numbering instead of that Spark rejects week-based
  letters. It is unstable on 3: h2_div_by_column (invalid/warning/warning), h2_mod_by_column (warning/warning/invalid)
  and h2_to_date_mismatch (warning/valid/warning, flagged in 2 of 3 runs). Rules-only, v0.3 and v0.4 flag 11/12, all
  11 for the right reason, with no flips. Their 5 invalid verdicts come from the rules without an LLM call. All four
  miss h2_int_add_overflow.
