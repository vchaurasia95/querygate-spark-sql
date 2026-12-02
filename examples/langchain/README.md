# QueryGate in a LangChain text-to-SQL agent

A text-to-SQL agent writes Spark SQL and runs it. Spark rejects some bad queries on its own, but not the ones that
run fine and return a wrong answer. `QueryGateMiddleware` checks each query the model writes before the SQL tool
runs. If QueryGate rejects the query, the tool is not called. The model gets QueryGate's explanation as the tool
result and rewrites the query.

```python
from langchain.agents import create_agent
from querygate_langchain import QueryGateMiddleware   # examples/langchain/querygate_langchain.py

agent = create_agent(
    model,                       # any LangChain chat model, e.g. "anthropic:claude-sonnet-4-5"
    tools=[run_spark_sql],       # your SQL tool: any tool whose argument is named query, sql or sql_query
    middleware=[QueryGateMiddleware(block_on=("invalid", "warning"), mode="rules")],
)
```

It needs LangChain 1.x (`create_agent` and agent middleware). The middleware reads only the tool call's
arguments, so it works with your own `@tool` functions, Databricks tools, or `langchain-community`'s
`sql_db_query`. To guard only some tools, pass `tool_names=[...]`.

## Run the demo

```bash
pip install querygate-spark "langchain>=1.0" pyspark    # pyspark (which needs Java) is optional
python examples/langchain/demo.py
```

You don't need an API key or database credentials. The model is scripted, so the run is the same every time. It
writes the `NOT IN` query that text-to-SQL models often write, then fixes it from QueryGate's feedback. The queries
run on a local SparkSession with two small tables. Without pyspark, or with `--no-spark`, they are only checked
and not executed.

```
Q: Which customers have never referred anyone?

  model -> run_spark_sql:
    SELECT customer_id, name
    FROM customers
    WHERE customer_id NOT IN (SELECT referred_by FROM customers)
  QueryGate blocked it; the model gets:
    QueryGate blocked this query before it ran (verdict: warning).
    - [not_in_subquery] NOT IN (subquery) returns no rows at all if the subquery returns any NULL. Use NOT EXISTS, or filter NULLs out inside the subquery.
    Rewrite the query to fix this and call the tool again.

  model -> run_spark_sql:
    SELECT c.customer_id, c.name
    FROM customers c
    WHERE NOT EXISTS (SELECT 1 FROM customers r WHERE r.referred_by = c.customer_id)
  QueryGate passed it; Spark returned:
     customer_id name
               3 Chen
               4  Dev
               5  Eli

A: Chen, Dev and Eli have never referred anyone.

Without QueryGate, the first query would have run with no error and returned 0 rows.
```

To use a real model, pass `--model provider:name`, for example `--model anthropic:claude-sonnet-4-5` with
`langchain-anthropic` installed and `ANTHROPIC_API_KEY` set.

## Options

| Argument | Default | Meaning |
|---|---|---|
| `block_on` | `("invalid",)` | Verdicts that stop the query. `invalid` covers syntax errors and queries Spark would reject. Add `"warning"` to also stop queries that run but are likely to return a wrong answer. `"error"` (QueryGate could not decide) is allowed unless you list it. |
| `tool_names` | all tools | Only check calls to these tools. |
| `sql_args` | `query`, `sql`, `sql_query` | The tool argument that holds the SQL. |
| `on_result` | none | `callback(sql, Result)` for every checked query, for logging or metrics. |
| `mode`, `model`, `api_key`, `timeout`, `suggest` | from `QUERYGATE_*` env | Passed to `querygate_spark.validate()`. `mode="rules"` never calls an LLM. |

A blocked call returns a `ToolMessage` with `status="error"`. Its `artifact["querygate"]` holds the full
`Result.to_dict()`.

## What it catches, and what it doesn't

In rules mode, QueryGate catches syntax errors and patterns that return wrong answers, such as `NOT IN` with a
NULL in the subquery, a `WHERE` filter that turns a `LEFT JOIN` into an inner join, and division that fails under
ANSI mode. It does not know your schema. Unknown tables or columns, and columns missing from `GROUP BY`, pass
QueryGate. Spark rejects those itself, and its error reaches the model through the tool as usual.

## Without LangChain

`check()` in the same file works in any "LLM writes SQL, we run it" loop:

```python
from querygate_langchain import QueryGateRejected, check

try:
    check(sql, block_on=("invalid", "warning"), mode="rules")
    rows = spark.sql(sql).collect()
except QueryGateRejected as e:
    feedback_for_llm = str(e)     # send this back to the model and ask for a rewrite
```
