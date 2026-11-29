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
