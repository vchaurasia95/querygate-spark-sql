# QueryGate benchmark report: v0.1 → v0.2 → v0.3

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
