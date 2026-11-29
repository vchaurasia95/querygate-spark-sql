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
