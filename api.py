"""Programmatic entry point: validate(sql) -> dict.

Each call uses a fresh coordinator and a fresh in-memory ADK session, so
calls are independent. No module-level side effects.
"""
import asyncio
import contextlib
import io
import json
import re
import time
import uuid

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from . import pipeline
from .custom_agent import coordinator_agent as _coord
from .tools.syntax_validator import validate_sql_syntax

_STAGES = {"ModelBasedValidatorAgent": "model_validator",
           "ErrorInterpreterAgent": "error_interpreter"}
_FENCED = re.compile(r"`{3}(?:json)?\s*(\{.*?\})\s*`{3}", re.S)


def _parse(text):
    """Return (isValidSQL, summary, output_format, output_error)."""
    if not text:
        return None, None, "output_error", "no final response"
    s = text.strip()
    try:
        obj, fmt = json.loads(s), "json"
    except ValueError:
        m = _FENCED.search(s)
        if not m:
            return None, None, "output_error", "non-JSON response"
        try:
            obj, fmt = json.loads(m.group(1)), "fenced_json"
        except ValueError:
            return None, None, "output_error", "non-JSON response"
    if not isinstance(obj, dict) or "isValidSQL" not in obj:
        return None, None, "output_error", "JSON missing isValidSQL"
    v = obj["isValidSQL"]
    if isinstance(v, str):
        v = v.strip().lower() == "true"
    return bool(v), obj.get("summary"), fmt, None


async def validate_async(sql: str, model: str = pipeline.MODEL,
                         capture_instruction: bool = False) -> dict:
    timing, captured = {}, {}

    def timed_validate(q):
        t0 = time.perf_counter()
        out = validate_sql_syntax(q)
        timing["parser_ms"] = (time.perf_counter() - t0) * 1000
        timing["llm_start"] = time.perf_counter()
        timing["parser"] = out
        return out

    def before_model(callback_context, llm_request):
        if capture_instruction:
            captured["instruction"] = str(llm_request.config.system_instruction)
        return None

    coordinator = pipeline.build_coordinator(model, before_model)
    svc = InMemorySessionService()
    sid = str(uuid.uuid4())
    await svc.create_session(app_name="querygate", user_id="api", session_id=sid, state={})
    runner = Runner(agent=coordinator, app_name="querygate", session_service=svc)
    msg = types.Content(role="user", parts=[types.Part(text=sql)])

    final_text, author = None, None
    original = _coord.validate_sql_syntax
    _coord.validate_sql_syntax = timed_validate
    t0 = time.perf_counter()
    try:
        # the coordinator prints debug output; keep the API quiet
        with contextlib.redirect_stdout(io.StringIO()):
            async for ev in runner.run_async(user_id="api", session_id=sid, new_message=msg):
                if ev.author in _STAGES and ev.content and ev.content.parts and not ev.partial:
                    txt = "".join(p.text or "" for p in ev.content.parts
                                  if not getattr(p, "thought", False))
                    if txt.strip():
                        final_text, author = txt, ev.author
    finally:
        _coord.validate_sql_syntax = original
    t_end = time.perf_counter()

    verdict, summary, fmt, err = _parse(final_text)
    parser = timing.get("parser", {})
    result = {
        "isValidSQL": verdict,
        "summary": summary,
        "stage": _STAGES.get(author),
        "parser_valid": parser.get("valid"),
        "parser_message": parser.get("message"),
        "latency_ms": {
            "parser": timing.get("parser_ms"),
            "llm": (t_end - timing["llm_start"]) * 1000 if "llm_start" in timing else None,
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
    """Validate one Spark SQL query. Returns verdict, summary, deciding stage,
    per-stage latency (ms) and the raw model response."""
    return asyncio.run(validate_async(sql, model, capture_instruction))
