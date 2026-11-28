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