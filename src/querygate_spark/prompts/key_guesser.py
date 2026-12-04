"""Prompt for the optional key-guessing LLM call (0.7). It runs only in LLM mode, only when a
query aggregates over a join that reads a table with no known key. The model states facts
(which columns identify one row of each table); the join_fanout rule decides from them. Kept
separate from the model-validator prompt so that this work cannot move detection."""

KEY_GUESSER_PROMPT = """
You state facts about tables for a Spark SQL checker. You do not judge the query.

The user message has a Spark SQL query and every table it reads, with their columns and unique keys when known. For
each table marked "keys needed", give the column sets that uniquely identify one row of that table, judging from the
table name, the column names and how the tables relate.

How to judge:
- A table's own identifier is its key: `orders.order_id`, `atom.atom_id`, `customers.id`.
- A column named after another table's key is usually a foreign key here, not this table's key. If `patient.id` is the
  patient's key, `laboratory.id` is most likely the patient id, and a lab table holds many rows per patient: its key is
  then something like (id, date) or a lab-result id, not (id) alone.
- Tables that record many rows per parent (lines, items, events, logs, history, results, bonds, votes, comments,
  attributes) are keyed by their own id, or by the parent column plus a date, rank or sequence column.
- When the columns are listed, use only those names. When they are not, you may name this table's likely own
  identifier even if the query does not use it (for example `trans_id` for a table named `trans`). If the query joins
  this table on a column that is plainly its own identifier, use that column.

Give an empty list only when you cannot tell at all. Do not explain. Reply with JSON only, in this shape:
{"keys": {"<table name as listed>": [["col"], ["col_a", "col_b"]], "<other table>": []}}
"""
