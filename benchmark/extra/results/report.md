# extra1 results (QueryGate 0.6.0, 2026-12-02)

Ground truth: Apache Spark 4.0.1, ANSI on. rules: one run (deterministic). rules + LLM:
gemini/gemini-2.5-flash, 3 runs. A bug counts as **caught** when QueryGate returns `warning` or `invalid`; a
**false positive** is `warning` or `invalid` on a `correct` query. See [../README.md](../README.md) for caveats:
this set is not held out.

## Summary

| Group | Queries | rules | rules + LLM (3 runs) |
|---|---|---|---|
| Real bugs (silent or runtime) | 01, 02, 03, 05, 08, 11, 12, 13, 14 | **6 of 9** (missed 03, 08, 12) | **8 of 9 in every run**; 12 caught in 1 of 3 runs |
| Spark analysis errors | 06, 15 | 2 of 2 invalid | 2 of 2 invalid (rules; no LLM call) |
| Warning case | 04 | warning | warning |
| Correct queries | 07, 10, 16, 17, 18, 19 | **0 false positives** | **0 false positives** in all 3 runs |

- **Latency:** rules 0.3 to 1.8 ms. rules + LLM about 0.5 to 0.9 s per LLM call (first call 3.2 s, cold start).
  Queries the rules mark invalid stay at about 1 ms because the LLM is not called.
- **Consistency:** 18 of 19 queries got the same verdict in all 3 LLM runs. 12 flipped (valid, warning, valid).
  The LLM repeated a rules warning on 01 (run 1) and 09 (run 3) without changing the verdict.
- **Rule gaps found:** `left_join_where_filter` does not cover the mirror case, RIGHT JOIN with a WHERE filter on
  the left table (08). No rule checks a literal `to_timestamp` input against its pattern (12). Fan-out (03) is left
  to the LLM, as designed.

## Per query

| id | label | Spark EXPLAIN | Spark run (ANSI on) | rules | rules + LLM (runs 1, 2, 3) | reason correct? | notes |
|---|---|---|---|---|---|---|---|
| extra_01 | faulty | OK | OK, wrong answer | warning | warning ×3 | yes | 1 row; reference returns 3 |
| extra_02 | faulty | OK | OK, wrong answer | warning | warning ×3 | yes | 0 rows (NULL customer_id); NOT EXISTS returns customer 3 |
| extra_03 | faulty | OK | OK, wrong answer | valid | warning ×3 (LLM) | rules: missed; LLM: yes | order 10 totals 150 instead of 50 |
| extra_04 | warning | OK | OK | warning | warning ×3 | yes | |
| extra_05 | faulty | OK | OK, wrong answer | warning | warning ×3 | yes | 0 rows; IS NULL returns 1 |
| extra_06 | faulty | FAIL | ANALYSIS_FAIL (MISSING_GROUP_BY) | invalid | invalid ×3 | yes | |
| extra_07 | correct | OK | OK | valid | valid ×3 | n/a | |
| extra_08 | faulty | OK | OK, wrong answer | valid | warning ×3 (LLM) | rules: missed; LLM: partial | LLM conclusion right, but it calls `orders` the right-hand table |
| extra_09 | duplicate | OK | OK | warning | warning ×3 | yes | excluded from counts |
| extra_10 | correct | OK | OK | valid | valid ×3 | n/a | |
| extra_11 | faulty | FAIL (constant folding) | RUNTIME_FAIL (INVALID_INDEX_OF_ZERO) | invalid | invalid ×3 | yes | |
| extra_12 | faulty | FAIL (constant folding) | RUNTIME_FAIL (CANNOT_PARSE_TIMESTAMP) | valid | valid, warning, valid | rules: missed; LLM: yes in run 2 | ANSI off returns NULL |
| extra_13 | faulty | OK | RUNTIME_FAIL (INVALID_PARAMETER_VALUE.PATTERN) | invalid | invalid ×3 | yes | |
| extra_14 | faulty | OK | RUNTIME_FAIL (DIVIDE_BY_ZERO) | warning | warning ×3 | yes | data-dependent; ANSI off returns NULL |
| extra_15 | faulty | FAIL | ANALYSIS_FAIL (UNSUPPORTED_EXPR_FOR_OPERATOR) | invalid | invalid ×3 | yes | |
| extra_16 | correct | OK | OK | valid | valid ×3 | n/a | |
| extra_17 | correct | OK | OK | valid | valid ×3 | n/a | |
| extra_18 | correct | OK | OK | valid | valid ×3 | n/a | |
| extra_19 | correct | OK | OK | valid | valid ×3 | n/a | |

The rules + LLM run used `pip install "querygate-spark[llm]"`. A plain `pip install querygate-spark` has no
LiteLLM, and `mode="llm"` then returns `error` for every query.
