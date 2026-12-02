"""Tests for examples/langchain (the QueryGate guard for LangChain agents). No network, no Spark.

check() needs only querygate_spark; the agent tests run when LangChain 1.x is
installed and are skipped otherwise."""
import os
import sys

import pytest

EXAMPLE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "langchain")
if EXAMPLE not in sys.path:
    sys.path.insert(0, EXAMPLE)

import querygate_langchain as qg  # noqa: E402

NOT_IN = "SELECT id FROM customers WHERE id NOT IN (SELECT referred_by FROM customers)"
BROKEN = "SELECT id, status FROM orders WHERE status IN ('paid', 'open' ORDER BY id"
GOOD = "SELECT region, COUNT(*) AS n FROM customers GROUP BY region"


def test_check_blocks_invalid_by_default_and_allows_warning():
    with pytest.raises(qg.QueryGateRejected) as e:
        qg.check(BROKEN, mode="rules")
    assert e.value.result.verdict == "invalid"
    assert "QueryGate blocked" in str(e.value) and "Syntax error" in str(e.value)
    assert qg.check(NOT_IN, mode="rules").verdict == "warning"
    assert qg.check(GOOD, mode="rules").verdict == "valid"


def test_check_blocks_warning_when_asked():
    with pytest.raises(qg.QueryGateRejected) as e:
        qg.check(NOT_IN, block_on=("invalid", "warning"), mode="rules")
    assert "[not_in_subquery]" in str(e.value)


def _agent(calls, middleware, ran):
    pytest.importorskip("langchain.agents.middleware")
    from langchain.agents import create_agent
    from langchain_core.messages import AIMessage
    from langchain_core.tools import tool
    import demo

    @tool
    def run_spark_sql(query: str) -> str:
        """Run Spark SQL."""
        ran.append(query)
        return "rows"

    @tool
    def lookup(name: str) -> str:
        """Not a SQL tool."""
        ran.append(name)
        return "ok"

    msgs = [AIMessage(content="", tool_calls=[{"id": f"c{i}", "name": n, "args": a}]) for i, (n, a) in enumerate(calls)]
    model = demo.ScriptedModel(messages=iter(msgs + [AIMessage(content="done")]))
    return create_agent(model, tools=[run_spark_sql, lookup], middleware=[middleware])


def test_middleware_blocks_before_the_tool_runs():
    pytest.importorskip("langchain.agents.middleware")
    ran, seen = [], []
    gate = qg.QueryGateMiddleware(block_on=("invalid", "warning"), mode="rules",
                                  on_result=lambda sql, r: seen.append(r.verdict))
    agent = _agent([("run_spark_sql", {"query": NOT_IN}), ("run_spark_sql", {"query": GOOD}),
                    ("lookup", {"name": NOT_IN})], gate, ran)
    out = agent.invoke({"messages": [{"role": "user", "content": "q"}]})
    tool_msgs = [m for m in out["messages"] if m.type == "tool"]
    assert [m.status for m in tool_msgs] == ["error", "success", "success"]
    assert "not_in_subquery" in tool_msgs[0].content
    assert tool_msgs[0].artifact["querygate"]["verdict"] == "warning"
    assert ran == [GOOD, NOT_IN]       # the blocked query never ran; non-SQL args are not checked
    assert seen == ["warning", "valid"]


def test_middleware_tool_names_limits_what_is_checked():
    pytest.importorskip("langchain.agents.middleware")
    ran = []
    gate = qg.QueryGateMiddleware(tool_names=["other_tool"], mode="rules")
    agent = _agent([("run_spark_sql", {"query": BROKEN})], gate, ran)
    agent.invoke({"messages": [{"role": "user", "content": "q"}]})
    assert ran == [BROKEN]


def test_demo_runs_without_spark(capsys):
    pytest.importorskip("langchain.agents.middleware")
    import demo
    demo.main(["--no-spark"])
    out = capsys.readouterr().out
    assert "QueryGate blocked it; the model gets:" in out
    assert "[not_in_subquery]" in out
    assert "QueryGate passed it" in out
