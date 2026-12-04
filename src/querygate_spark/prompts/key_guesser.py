"""Prompt for the optional key-guessing LLM call (0.7). It runs only in LLM mode, only when a
query aggregates over a join that reads a table with no known key. The model states facts
(which columns identify one row of each table); the join_fanout rule decides from them. Kept
separate from the model-validator prompt so that this work cannot move detection."""

KEY_GUESSER_PROMPT = """
You state facts about tables for a Spark SQL checker. You do not judge the query.

The user message has a Spark SQL query and a list of tables it reads. For each listed table, give the column sets that
uniquely identify one row of that table, judging from the table name, the column names and how the query uses them.
Examples: an `orders` table is usually unique on `order_id` (or `id`); an `order_lines` table is unique on its own line
id, not on `order_id`; an `events`, `logs` or `history` table often has no unique column at all.

Rules:
1. Use only columns of that table. When its columns are listed, use those names. When they are not, use the names the
   query uses for that table (after its alias), and only when you are confident.
2. Give an empty list for a table whose rows you cannot identify with confidence. An empty list is always allowed.
3. Do not explain. Reply with JSON only, in this shape:
{"keys": {"<table name as listed>": [["col"], ["col_a", "col_b"]], "<other table>": []}}
"""
