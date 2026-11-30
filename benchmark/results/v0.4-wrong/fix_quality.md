# Fix quality: v0.4 on heldout3 (hand check, 2026-11-30)

Question: when v0.4 flags a heldout3 faulty query for the right reason, is the fix it suggests correct?
Input: every distinct warning text across the 3 runs in `v0.4/gatekeeper.jsonl` (rule and LLM messages),
compared with the query's reference SQL and fault note in `wrong-answer-truth/truth.jsonl`. No new LLM calls.
A query counts as **wrong** if any run suggests a fix that would still give a wrong answer or is not valid
Spark SQL, and **minor** if a fix is right in idea but has a small error. Single grader, not blind to the
reference SQL; treat it as a first pass.

| result | queries |
|---|---|
| hits checked (right reason, majority of 3 runs) | 33 |
| every suggested fix correct (or no fix offered in some runs) | 27 |
| minor problem in a fix | 3 |
| wrong fix | 3 |

## Wrong fixes (all in the fan-out / DISTINCT family)

| id | suggested fix | why it is wrong |
|---|---|---|
| f_fanout_items_sum | "a subquery or DISTINCT"; another run: `SUM(DISTINCT o.amount)` | merges different orders with equal amounts |
| f_fanout_payments_sum | "aggregating o.amount before joining, or using `SUM(DISTINCT o.amount)` if o.amount is unique per order" | first half is right; the DISTINCT option merges equal amounts |
| f_distinct_masks_sum | `SUM(o.amount)`, or `SUM(DISTINCT o.order_id, o.amount)` | `SUM(o.amount)` still fans out over payments; the second is not valid Spark SQL (reference uses `EXISTS`) |

The model gets the related count case right: on f_fanout_order_count it suggests `COUNT(DISTINCT o.order_id)`,
which matches the reference. The failure is specific to sums of a parent-level amount.

## Minor problems

| id | suggested fix | problem |
|---|---|---|
| f_comma_join_revenue | `ON oi.product_id = p.id` | right join, guessed column name (`products` has `product_id`) |
| f_last_tag_off_by_one | `tags[size(tags) - 1]` (one run) | fails under ANSI on an empty array; the others suggest `try_element_at`, which is safe |
| f_through_june_30 | `order_ts <= '2025-06-30 23:59:59.999...'` (one run) | not a usable literal; the same run also gives the correct `order_ts < '2025-07-01'` |

## Correct (27)

f_and_or_customers, f_and_or_regions, f_avg_of_avgs_amount, f_avg_of_avgs_qty, f_between_july,
f_between_single_day, f_comma_join_names, f_count_col_amount, f_count_col_coupon_total, f_count_col_region_total,
f_distinct_masks_count, f_element_at_third, f_eq_null_coupon, f_eq_null_region_count, f_fanout_order_count,
f_int_div_avg, f_int_div_ratio, f_left_join_where_method, f_left_join_where_status, f_limit_cheapest_product,
f_limit_top2_orders, f_neq_null_coupon_count, f_not_in_orders, f_not_in_payments, f_self_join_customer_pairs,
f_self_join_product_pairs, f_sort_lowest_price_desc

Not checked: the 3 misses (f_overflow_doubled_sum, f_overflow_increment, f_sort_top_spenders_asc), which give no fix.
