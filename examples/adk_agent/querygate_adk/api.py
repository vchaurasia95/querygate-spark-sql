"""Programmatic entry point: validate(sql) -> dict.

Pipeline: SQLGlot parse -> deterministic rules -> LLM.
- SQLGlot ParseError        -> error interpreter (LLM) explains it
- a certain rule failure    -> verdict "invalid" from the rules, no LLM call
- otherwise                 -> model validator (LLM); rule warnings are merged in

Each call uses a fresh coordinator and a fresh in-memory ADK session, so
calls are independent. No module-level side effects.
"""
import asyncio
import contextlib
import io
import json
import re
import time
import types as pytypes
import uuid

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from . import pipeline
from .custom_agent import coordinator_agent as _coord
from querygate_spark import rules as _rules
from querygate_spark.parser import validate_sql_syntax

_STAGES = {"ModelBasedValidatorAgent": "model_validator",
           "ErrorInterpreterAgent": "error_interpreter",
           _coord.RULES_AUTHOR: "rules"}
_FENCED = re.compile(r"`{3}(?:json)?\s*(\{.*?\})\s*`{3}", re.S)


def _parse_obj(text):
    """Return (obj | None, output_format, output_error)."""
    if not text:
        return None, "output_error", "no final response"
    s = text.strip()
    try:
        obj, fmt = json.loads(s), "json"
    except ValueError:
        m = _FENCED.search(s)
        if not m:
            return None, "output_error", "non-JSON response"
        try:
            obj, fmt = json.loads(m.group(1)), "fenced_json"
        except ValueError:
            return None, "output_error", "non-JSON response"
    if not isinstance(obj, dict) or "isValidSQL" not in obj:
        return None, "output_error", "JSON missing isValidSQL"
    return obj, fmt, None


def _truthy(v):
    return v.strip().lower() == "true" if isinstance(v, str) else bool(v)


def _parse(text):
    """Return (isValidSQL, summary, output_format, output_error)."""
    obj, fmt, err = _parse_obj(text)
    if obj is None:
        return None, None, fmt, err
    return _truthy(obj["isValidSQL"]), obj.get("summary"), fmt, None


async def validate_async(sql: str, model: str = pipeline.MODEL,
                         capture_instruction: bool = False) -> dict:
    timing, captured = {}, {}

    def timed_validate(q):
        t0 = time.perf_counter()
        out = validate_sql_syntax(q)
        timing["parser_ms"] = (time.perf_counter() - t0) * 1000
        timing["parser"] = out
        timing["llm_start"] = time.perf_counter()
        return out

    def timed_check(q, tree=None):
        t0 = time.perf_counter()
        out = _rules.check(q, tree)
        timing["rules_ms"] = (time.perf_counter() - t0) * 1000
        timing["llm_start"] = time.perf_counter()
        return out

    def before_model(callback_context, llm_request):
        timing["llm_called"] = True
        if capture_instruction:
            captured["instruction"] = str(llm_request.config.system_instruction)
        return None

    coordinator = pipeline.build_coordinator(model, before_model)
    svc = InMemorySessionService()
    sid = str(uuid.uuid4())
    await svc.create_session(app_name="querygate", user_id="api", session_id=sid, state={})
    runner = Runner(agent=coordinator, app_name="querygate", session_service=svc)
    msg = types.Content(role="user", parts=[types.Part(text=sql)])

    final_text, author, findings = None, None, []
    orig_validate, orig_rules = _coord.validate_sql_syntax, _coord.rule_checks
    _coord.validate_sql_syntax = timed_validate
    _coord.rule_checks = pytypes.SimpleNamespace(check=timed_check, verdict=_rules.verdict)
    t0 = time.perf_counter()
    try:
        # the coordinator prints debug output; keep the API quiet
        with contextlib.redirect_stdout(io.StringIO()):
            async for ev in runner.run_async(user_id="api", session_id=sid, new_message=msg):
                if ev.author == _coord.RULES_AUTHOR and ev.actions and ev.actions.state_delta:
                    findings = ev.actions.state_delta.get("rule_findings", findings)
                if ev.author in _STAGES and ev.content and ev.content.parts and not ev.partial:
                    txt = "".join(p.text or "" for p in ev.content.parts
                                  if not getattr(p, "thought", False))
                    if txt.strip():
                        final_text, author = txt, ev.author
    finally:
        _coord.validate_sql_syntax, _coord.rule_checks = orig_validate, orig_rules
    t_end = time.perf_counter()

    obj, fmt, err = _parse_obj(final_text)
    verdict = _truthy(obj["isValidSQL"]) if obj else None
    warnings = [f["message"] for f in findings if f["severity"] == "warning"]
    # Rule warnings come first. The LLM's warning is added unless it repeats a
    # rule finding (it mentions a token a rule already flagged); it may point at
    # a different problem, such as a semantic hazard the rules cannot see.
    if obj and verdict and _truthy(obj.get("warning", False)):
        llm_warning = obj.get("warning_message") or obj.get("summary")
        rule_tokens = [str(f.get("token", "")).lower() for f in findings if f["severity"] == "warning"]
        duplicate = any(t and len(t) > 2 and t in (llm_warning or "").lower() for t in rule_tokens)
        if llm_warning and not duplicate:
            warnings.append(llm_warning)
    stage = _STAGES.get(author)
    parser = timing.get("parser", {})
    result = {
        "isValidSQL": verdict,
        "warning": bool(verdict and warnings),
        "warnings": warnings if verdict else [],
        "summary": obj.get("summary") if obj else None,
        "stage": stage,
        "llm_called": bool(timing.get("llm_called")),
        "rule_findings": findings,
        "parser_valid": parser.get("valid"),
        "parser_message": parser.get("message"),
        "latency_ms": {
            "parser": timing.get("parser_ms"),
            "rules": timing.get("rules_ms"),
            "llm": ((t_end - timing["llm_start"]) * 1000
                    if timing.get("llm_called") and "llm_start" in timing else None),
            "total": (t_end - t0) * 1000,
        },
        "raw_response": final_text,
        "output_format": fmt,
        "output_error": err,
    }
    if capture_instruction:
        result["rendered_instruction"] = captured.get("instruction")
    return result


def validate(sql: str, model: str = pipeline.MODEL, capture_instruction: bool = False) -> dict:
    """Validate one Spark SQL query. Returns the verdict (isValidSQL), a
    warning flag with messages for queries that are valid but may fail or
    silently return NULL at runtime, a summary, the deciding stage
    ("rules", "model_validator" or "error_interpreter"), per-stage latency
    (ms) and the raw response."""
    return asyncio.run(validate_async(sql, model, capture_instruction))
