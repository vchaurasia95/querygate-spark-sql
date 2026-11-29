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
