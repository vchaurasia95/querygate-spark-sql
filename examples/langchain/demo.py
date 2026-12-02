"""A LangChain text-to-SQL agent with QueryGate checking every query before Spark runs it.

Runs with no API keys and no database credentials:
  * the model is scripted (ScriptedModel below) so the run is repeatable. It makes a
    mistake real models often make, then fixes it from QueryGate's feedback.
    Pass --model provider:name (e.g. anthropic:claude-sonnet-4-5, with langchain-anthropic
    and ANTHROPIC_API_KEY) to use a real model instead.
  * queries run on a local SparkSession with two tiny in-memory tables if pyspark (and
    Java) are installed; otherwise they are only checked, not executed (dry run).

    pip install querygate-spark "langchain>=1.0" pyspark   # pyspark optional
    python examples/langchain/demo.py
"""
from __future__ import annotations

import argparse
import os
import sys
import warnings
from textwrap import indent

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "src"))  # uninstalled checkout

from langchain.agents import create_agent  # noqa: E402
from langchain_core.language_models.fake_chat_models import GenericFakeChatModel  # noqa: E402
from langchain_core.messages import AIMessage, ToolMessage  # noqa: E402
from langchain_core.tools import tool  # noqa: E402

from querygate_langchain import QueryGateMiddleware  # noqa: E402

SCHEMA = """customers(customer_id INT, name STRING, region STRING, referred_by INT)  -- referred_by is NULL for most customers
orders(order_id INT, customer_id INT, amount DOUBLE, status STRING)"""

QUESTION = "Which customers have never referred anyone?"

# What a text-to-SQL model often writes for this question: the NOT IN trap. referred_by
# contains NULLs, so the query runs on Spark without any error and returns zero rows.
FIRST_TRY = """SELECT customer_id, name
FROM customers
WHERE customer_id NOT IN (SELECT referred_by FROM customers)"""
# The rewrite after QueryGate's feedback reaches the model.
SECOND_TRY = """SELECT c.customer_id, c.name
FROM customers c
WHERE NOT EXISTS (SELECT 1 FROM customers r WHERE r.referred_by = c.customer_id)"""


class ScriptedModel(GenericFakeChatModel):
    """Stands in for a real chat model so the demo is deterministic and needs no API key."""

    def bind_tools(self, tools, **kwargs):
        return self


def scripted_model() -> ScriptedModel:
    call = lambda i, sql: AIMessage(content="", tool_calls=[  # noqa: E731
        {"id": f"call_{i}", "name": "run_spark_sql", "args": {"query": sql}}])
    return ScriptedModel(messages=iter([
        call(1, FIRST_TRY),
        call(2, SECOND_TRY),
        AIMessage(content="Chen, Dev and Eli have never referred anyone."),
    ]))


def local_spark():
    try:
        from pyspark.sql import SparkSession
    except ImportError:
        return None
    spark = (SparkSession.builder.master("local[1]").appName("querygate-langchain-demo")
             .config("spark.ui.enabled", "false").config("spark.ui.showConsoleProgress", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .config("spark.sql.execution.arrow.pyspark.enabled", "false").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    spark.createDataFrame(
        [(1, "Ana", "EU", None), (2, "Ben", "US", 1), (3, "Chen", "APAC", 1), (4, "Dev", "US", None),
         (5, "Eli", "EU", 2)],
        "customer_id INT, name STRING, region STRING, referred_by INT").createOrReplaceTempView("customers")
    spark.createDataFrame(
        [(10, 1, 120.0, "paid"), (11, 2, 80.0, "paid"), (12, 3, 50.0, "open"), (13, 4, 200.0, "paid")],
        "order_id INT, customer_id INT, amount DOUBLE, status STRING").createOrReplaceTempView("orders")
    return spark


def spark_sql_tool(spark, max_rows: int = 50):
    @tool
    def run_spark_sql(query: str) -> str:
        """Run one Spark SQL query and return the rows."""
        if spark is None:
            return "Dry run: QueryGate passed this query (install pyspark to execute it)."
        return spark.sql(query).limit(max_rows).toPandas().to_string(index=False)

    run_spark_sql.description += f" Tables:\n{SCHEMA}"
    return run_spark_sql


def print_transcript(messages) -> None:
    for m in messages:
        if isinstance(m, AIMessage):
            for c in m.tool_calls:
                print("\n  model -> run_spark_sql:\n" + indent(c["args"]["query"], "    "))
        elif isinstance(m, ToolMessage):
            head = "  QueryGate blocked it; the model gets:" if m.status == "error" else "  QueryGate passed it; Spark returned:"
            print(head + "\n" + indent(m.content, "    "))


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--model", help="a real model, e.g. anthropic:claude-sonnet-4-5 (default: scripted)")
    ap.add_argument("--no-spark", action="store_true", help="check queries without executing them")
    args = ap.parse_args(argv)
    warnings.filterwarnings("ignore", module="pyspark")

    spark = None if args.no_spark else local_spark()
    if spark is None:
        print("Dry run: queries are checked by QueryGate but not executed.")

    # The integration is this one middleware. block_on adds "warning" so queries that
    # would run but return a wrong answer go back to the model too, not only Spark errors.
    # mode="rules" keeps QueryGate offline; drop it to let QueryGate also use its LLM
    # reviewer when QUERYGATE_MODEL and a key are configured.
    gate = QueryGateMiddleware(block_on=("invalid", "warning"), mode="rules")

    agent = create_agent(args.model or scripted_model(), tools=[spark_sql_tool(spark)], middleware=[gate],
                         system_prompt=f"Answer questions by writing Spark SQL. Tables:\n{SCHEMA}")

    print(f"\nQ: {QUESTION}")
    out = agent.invoke({"messages": [{"role": "user", "content": QUESTION}]})
    print_transcript(out["messages"])
    print(f"\nA: {out['messages'][-1].content}")

    if spark is not None:
        n = spark.sql(FIRST_TRY).count()
        print(f"\nWithout QueryGate, the first query would have run with no error and returned {n} rows.")
        spark.stop()


if __name__ == "__main__":
    main()
