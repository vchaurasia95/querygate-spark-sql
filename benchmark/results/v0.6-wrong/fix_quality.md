# 0.6 suggested fixes on heldout3 (3 runs, `--suggest`)

Run: `run_gatekeeper.py --impl pkg --split heldout3 --runs 3 --suggest` on gemini/gemini-2.5-flash, 180 records,
0 errors. Same rubric as `v0.4-wrong/fix_quality.md` and `v0.5b-wrong/fix_quality.md`: one grade per id, from the
suggestions across its runs (correct / minor / wrong). Only LLM warnings get a suggestion; rule findings are
deterministic and carry their fix in the message text, so they are not graded here.

## Detection
The model-validator prompt is byte-identical to v0.5b (tests check that the detection call is the same with
suggestions on and off). Faulty ids caught in at least 2 of 3 runs: 32/36 (v0.5b: 33/36). Correct ids flagged:
3/24 in both, all by deterministic rules (CAST / division hazards). Only two ids changed run counts:
f_count_col_amount 2 -> 1 and f_overflow_doubled_sum 0 -> 1. Both were already unstable in v0.5b, so this is
run-to-run noise from the model, not a prompt effect.

## Fix grades (ids with an LLM warning in any run: 26 faulty ids)
| grade | ids |
|---|---|
| correct (23) | f_and_or_customers, f_and_or_regions, f_avg_of_avgs_amount, f_avg_of_avgs_qty, f_between_july, f_between_single_day, f_count_col_amount, f_count_col_coupon_total, f_count_col_region_total, f_distinct_masks_count, f_distinct_masks_sum, f_element_at_third, f_fanout_items_sum, f_fanout_order_count, f_fanout_payments_sum, f_int_div_avg, f_int_div_ratio, f_last_tag_off_by_one, f_left_join_where_method, f_overflow_doubled_sum, f_self_join_customer_pairs, f_sort_lowest_price_desc, f_through_june_30 |
| minor (2) | f_comma_join_names (run 1 states `o.customer_id = c.customer_id` without a condition; runs 2-3 say "if orders are linked by a customer ID"), f_self_join_product_pairs (`a.name < b.name` is right only if names are unique) |
| wrong (1) | f_comma_join_revenue (runs 1 and 3 give `oi.product_id = p.id`, a guessed key; run 2 is a safe description in words) |

## The known wrong patterns from 0.4 / 0.5
| pattern | 0.6 |
|---|---|
| `SUM(DISTINCT amount)` for a join fan-out | gone: f_distinct_masks_sum now says EXISTS + plain SUM; no suggestion uses DISTINCT to undo a join |
| "aggregate the parent table before joining" | gone: fan-out fixes are EXISTS, drop the unused join, or aggregate the child (payments) per order_id first |
| `order_ts <= 'YYYY-MM-DD'` on a timestamp | gone: f_through_june_30 gives `order_ts < '2025-07-01'`; BETWEEN cases give half-open ranges |
| `tags[size(tags) - 1]` | gone: `CASE WHEN size(tags) > 0 THEN element_at(tags, -1) END` |
| guessed column names | still once: `p.id` in f_comma_join_revenue (2 of 3 runs) |

## Cost
Suggestion call ran on 71 of 180 records. Latency of that call: median 1.8 s, max 27.3 s (one outlier); detection
call median 3.9 s on the same records.

The fix prompt was written after seeing heldout3's failures, so heldout3 is not blind for fixes. A fresh fix set
(10-20 queries written by someone else) is still to do, per the design.
