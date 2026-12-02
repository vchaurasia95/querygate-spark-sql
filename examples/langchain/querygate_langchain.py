"""QueryGate guard for LangChain agents: check LLM-generated Spark SQL before it runs.

QueryGateMiddleware is a LangChain 1.x agent middleware. It sees every tool call the
model makes; when the call carries a SQL string, it runs querygate_spark.validate()
first. If QueryGate rejects the query, the tool is not called: the model gets an
error ToolMessage that says what is wrong, and rewrites the query on its next step.

    from langchain.agents import create_agent
    from querygate_langchain import QueryGateMiddleware

    agent = create_agent(model, tools=[run_spark_sql],
                         middleware=[QueryGateMiddleware(block_on=("invalid", "warning"))])

It works with any SQL tool, including your own @tool functions, Databricks tools and
langchain-community's sql_db_query, because it looks only at the tool call's arguments.
check() and QueryGateRejected are usable without LangChain, e.g. in a plain
"LLM writes SQL, we run it" script.
"""
from __future__ import annotations

import logging
from typing import Any, Callable, Iterable, Optional

from querygate_spark import Result, validate

log = logging.getLogger("querygate.guard")

DEFAULT_BLOCK_ON = ("invalid",)
DEFAULT_SQL_ARGS = ("query", "sql", "sql_query")


class QueryGateRejected(Exception):
    """Raised by check() for a query QueryGate rejected. str(e) is written for the LLM to read."""

    def __init__(self, sql: str, result: Result):
        self.sql = sql
        self.result = result
        super().__init__(feedback(result))


def feedback(result: Result) -> str:
    lines = [f"QueryGate blocked this query before it ran (verdict: {result.verdict})."]
    for m in result.messages:
        lines.append(f"- {'[' + m.rule + '] ' if m.rule else ''}{m.text}")
        if m.suggestion:
            lines.append(f"  Suggested fix (not verified): {m.suggestion}")
    lines.append("Rewrite the query to fix this and call the tool again.")
    return "\n".join(lines)


def check(sql: str, *, block_on: Iterable[str] = DEFAULT_BLOCK_ON, **validate_kwargs) -> Result:
    """Validate sql; raise QueryGateRejected if its verdict is in block_on, else return the Result.

    block_on: default ("invalid",) stops syntax errors and queries Spark would reject.
    Add "warning" to also stop queries that run but are likely to return a wrong answer.
    A verdict of "error" (QueryGate could not decide, e.g. its LLM call failed in
    mode="llm") is logged and allowed unless "error" is in block_on.
    Other keyword arguments (mode, model, api_key, timeout, suggest) go to validate().
    """
    result = validate(sql, **validate_kwargs)
    if result.verdict in set(block_on):
        log.info("QueryGate blocked query (%s): %s", result.verdict, result.summary)
        raise QueryGateRejected(sql, result)
    if result.verdict == "warning":
        log.warning("QueryGate warning (query allowed): %s", result.summary)
    elif result.verdict == "error":
        log.warning("QueryGate could not check the query (allowed): %s", result.error)
    return result


try:
    from langchain.agents.middleware import AgentMiddleware
    from langchain_core.messages import ToolMessage
except ImportError:  # LangChain not installed: check() still works
    AgentMiddleware = object  # type: ignore[assignment,misc]
    ToolMessage = None  # type: ignore[assignment]


class QueryGateMiddleware(AgentMiddleware):  # type: ignore[misc,valid-type]
    """Check SQL in tool calls with QueryGate before the tool runs.

    tool_names: names of the tools to guard. None (default) guards any tool call that has
               a string argument named in sql_args.
    sql_args:  argument names that hold the SQL (default: query, sql, sql_query).
    block_on:  verdicts that stop the call (see check()).
    on_result: optional callback(sql, Result), called for every checked query.
    Other keyword arguments (mode, model, api_key, timeout, suggest) go to validate().
    """

    def __init__(self, *, tool_names: Optional[Iterable[str]] = None, sql_args: Iterable[str] = DEFAULT_SQL_ARGS,
                 block_on: Iterable[str] = DEFAULT_BLOCK_ON,
                 on_result: Optional[Callable[[str, Result], None]] = None, **validate_kwargs: Any):
        super().__init__()
        self.tool_names = set(tool_names) if tool_names is not None else None
        self.sql_args = tuple(sql_args)
        self.block_on = tuple(block_on)
        self.on_result = on_result
        self.validate_kwargs = validate_kwargs

    def _sql(self, call: dict) -> Optional[str]:
        if self.tool_names is not None and call.get("name") not in self.tool_names:
            return None
        args = call.get("args") or {}
        for k in self.sql_args:
            if isinstance(args.get(k), str):
                return args[k]
        return None

    def _gate(self, request) -> Optional[Any]:
        """Return a blocking ToolMessage, or None to let the tool run."""
        call = request.tool_call
        sql = self._sql(call)
        if sql is None:
            return None
        try:
            result = check(sql, block_on=self.block_on, **self.validate_kwargs)
            blocked = False
        except QueryGateRejected as e:
            result, blocked = e.result, True
        if self.on_result:
            self.on_result(sql, result)
        if not blocked:
            return None
        return ToolMessage(content=feedback(result), tool_call_id=call["id"], name=call.get("name"),
                           status="error", artifact={"querygate": result.to_dict()})

    def wrap_tool_call(self, request, handler):
        return self._gate(request) or handler(request)

    async def awrap_tool_call(self, request, handler):
        return self._gate(request) or await handler(request)
