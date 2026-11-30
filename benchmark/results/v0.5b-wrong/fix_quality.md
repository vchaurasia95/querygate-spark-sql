# Fix quality and detection: v0.5b vs v0.5 vs v0.4 on heldout3 (hand check, 2026-11-30)

v0.5b = 0.5.0 working tree: separate `suggestion` field, v0.5 rules (incl. 5c), v0.4 few-shot examples.
Majority of 3 runs. Grading as in `../v0.4-wrong/fix_quality.md`: **wrong** if any run suggests a fix that would
still give a wrong answer or is invalid; **minor** if right in idea with a small error. Rule-only findings carry the
rule's own (deterministic) fix. Single grader, not blind. heldout3 is not blind for this change: the prompt was
revised after seeing the v0.4 failures and after an ablation on two heldout3 queries.

| | v0.4 | v0.5 | v0.5b |
|---|---|---|---|
| hits (warning, majority) | 33 | 31 | 33 |
| fixes all correct | 27 | 26 | 29 |
| minor problem | 3 | 3 | 2 |
| wrong fix | 3 | 2 | 2 |
| false alarms / noise | 0 / 3 | 0 / 3 | 0 / 3 |
| flips | 1 | 1 | 1 (f_count_col_amount) |
| median / p95 ms | 3157 / 5133 | 3274 / 6536 | 2926 / 7249 |

heldout3 majority verdicts of v0.5b equal v0.4 on all 60 queries.
Earlier splits (1 run, vs v0.4-regression): dev60 one new noise (sha2_257: "257 is not a supported bit length ...
returns NULL", true but Spark runs it); heldout2 one new catch (h2_int_add_overflow). No losses.

## Wrong fixes (v0.5b)
| id | suggestion | why |
|---|---|---|
| f_fanout_payments_sum (1 run) | "... or use a conditional sum like SUM(DISTINCT o.amount) if o.amount is unique per order" | merges different orders with equal amounts; rule 5c forbids it. The other runs (aggregate first / EXISTS) are right. |
| f_through_june_30 (1 run) | "`order_ts < '2025-07-01'` or `order_ts <= '2025-06-30'`" | on a timestamp `<= '2025-06-30'` still stops at midnight |

## Minor (v0.5b)
| id | suggestion | problem |
|---|---|---|
| f_last_tag_off_by_one | `tags[size(tags) - 1]` or `element_at(tags, -1)` | both fail under ANSI on an empty array; `try_element_at(tags, -1)` is safe |
| f_comma_join_revenue (1 run) | `ON oi.product_id = p.id` | guessed column name (other runs hedge "if product_id is the common key") |

## Other observations
- Invented but hedged names: f_comma_join_names suggests `ON o.customer_id = c.customer_id` ("if a relationship ...
  is intended"). Correct for this schema, but the SQL never mentions customer_id, so it breaks rule 5c's letter.
- Some warning_messages again contain the fix (e.g. "order_count needs COUNT(DISTINCT o.order_id)"), copied from the
  v0.4 example style. Two warnings start with a rule heading ("Date ranges on timestamps that drop part of a day:").
- Fixed vs v0.4: f_fanout_items_sum no longer offers DISTINCT; f_distinct_masks_sum now suggests aggregating first
  or EXISTS (v0.4 suggested invalid SQL).
