# Fan-out benchmark (external): misqal's GrainTraps and BIRD-FanOut

This checks QueryGate's join fan-out detection on fan-out benchmarks published by someone else:
[misqal](https://github.com/ahmed-mahran/misqal), the code and data for *Mind the Trap As LLMs Guess the Data
Model: Grain-Aware Guards Against Fan-out in Text-to-SQL and Its Benchmarks* (A. M. Mahran, arXiv:2611.29009).
Run 2026-12-03 on misqal's commit of 2026-11-28. The queries are not copied here. The cases come from misqal's
`benchmarks/` files, and its README explains how to get them.

## Cases

Every query was transpiled from SQLite to Spark with SQLGlot. All of them transpiled.

| Set | trapped (should warn) | clean (should not) | intended repeat |
|---|---|---|---|
| GrainTraps (synthetic, 6 trap types) | 56 naive queries | 59 gold | – |
| BIRD-FanOut dev (2025-11-06 release) | 69: 33 inflated golds and 36 June 2024 golds that the release fixed | 69: corrected or released gold | 42: golds that count repeated rows on purpose |

Schemas:
- GrainTraps: the CREATE TABLE statements in misqal's `traps/generate.py`.
- BIRD: read from the dev SQLite databases (primary keys and unique indexes as declared). Keys measured on the
  data gave the same results.

## Results (rules mode, no LLM)

| Set | Schema | trapped: `join_fanout` | clean: `join_fanout` | intended: `join_fanout` |
|---|---|---|---|---|
| GrainTraps | none (0.6) | 0 / 56 | 0 / 59 | – |
| GrainTraps | DDL | **28 / 56** | **0 / 59** | – |
| BIRD-FanOut dev | none (0.6) | 0 / 69 | 0 / 69 | 0 / 42 |
| BIRD-FanOut dev | DDL | **53 / 69 (77%)** | **0 / 69** | 8 / 42 |

For comparison: 0.6 in LLM mode (gemini-2.5-flash, SQL only, no schema) named fan-out in 6 of 69 trapped and 2 of 69
clean BIRD dev queries.

LLM mode with the schema (gemini-2.5-flash), counting queries with a fan-out warning from the rule or the LLM:

| Set | LLM decides too | Rule owns fan-out when keys are known |
|---|---|---|
| BIRD dev trapped | 55 / 69 | 53 / 69 |
| BIRD dev clean | 8 / 69 | 1 / 69 |
| GrainTraps trapped | 31 / 56 | 28 / 56 |
| GrainTraps clean | 22 / 59 | 0 / 59 |

Most of the LLM's false fan-out warnings were on queries that already fixed it with DISTINCT or pre-aggregation, or
joined back for attributes with no aggregate after the join. A prompt note listing those cases did not help (34 to 35
false warnings): the model often said the query was safe and warned anyway. So when every table has a key, QueryGate
drops LLM fan-out warnings. The right column replays the same LLM responses with that filter. The one remaining
clean BIRD warning reads a table with no declared key, where the LLM still decides.

GrainTraps by trap type, with DDL:

| Trap | trapped | clean |
|---|---|---|
| chasm | 10 / 10 | 0 / 10 |
| projection_join | 6 / 6 | 0 / 6 |
| mn_mapping | 7 / 11 | 0 / 11 |
| rank_then_attach | 3 / 15 | 0 / 15 |
| fan | 2 / 10 | 0 / 10 |
| null_split | 0 / 4 | 0 / 4 |

## Inferred keys (LLM mode, `--infer-keys`)

Same cases with gemini-2.5-flash guessing the keys of tables that have none, and `join_fanout` deciding. "Keys
removed" uses the same schemas with every key deleted (columns kept).

| Rule flags | Declared keys | Keys removed, inferred | No schema, inferred |
|---|---|---|---|
| BIRD-FanOut dev trapped | 53 / 69 | 53 / 69 | 36 / 69 |
| BIRD-FanOut dev clean | 0 / 69 | 0 / 69 | 0 / 69 |
| BIRD-FanOut dev intended | 8 / 42 | 9 / 42 | 9 / 42 |
| GrainTraps trapped | 28 / 56 | 26 / 56 | 22 / 56 |
| GrainTraps clean | 0 / 59 | 0 / 59 | 0 / 59 |

323 of 337 guessed table keys matched a declared key exactly. A first prompt that saw only the tables needing keys
reached 25 of 69 on BIRD: it took `Laboratory.ID` (the patient id) as the lab table's key, and 26 of the 53 BIRD
catches go through that table. The prompt now shows every table in the query with its known keys and says that a
column named after another table's key is usually a foreign key. One table carries half the BIRD catches, so treat
the BIRD numbers as a few databases, not 69 independent cases. Without a schema the rule cannot tell which table an
unqualified column belongs to, which explains most of the gap to the schema runs.

## How to read it

- **Tuning.** The rule was developed on GrainTraps. Two fixes came from it: sources were counted per FROM clause
  instead of per visible CTE, and a measure that reads several tables is treated as one combined row. BIRD was not
  looked at until the rule was final, so the BIRD numbers are held out.
- **Misses.** Most misses repeat a value inside one wide table, with no join involved: an order's shipping fee
  stored on every order line, or `COUNT(driverId)` on a results table. Catching those needs each measure's grain
  (a functional dependency), not keys. That is the information misqal measures. Other misses attach a total
  without aggregating after the join (some m:n traps), or use a NULL group (`null_split`).
- **Intended repeats.** 8 of the 42 controls warn. They count a parent key over child rows, such as
  `COUNT(T1.Id)` over posts joined to votes, where the question means "number of votes". The count is right, but
  `COUNT(*)` or `COUNT(child.id)` would say so. The warning is debatable rather than wrong.
- **`unknown_column`** fired on none of the 180 BIRD queries (all of them run with a full schema).
