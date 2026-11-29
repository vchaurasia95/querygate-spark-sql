"""validate(): parser -> deterministic rules -> LLM, same logic as the
benchmarked ADK pipeline (v0.4), without ADK.

- SQLGlot ParseError: in LLM mode the error interpreter explains it; in rules
  mode the parser message is returned. Verdict: invalid.
- A certain ("invalid") rule finding short-circuits: no LLM call.
- Otherwise in LLM mode the model validator decides; rule warnings and the
  model's own warning are merged (the model's is dropped if it repeats a rule
  finding). In rules mode, rule warnings alone decide warning vs valid.
"""
from __future__ import annotations

import re
import time

from . import llm, rules
from .config import Settings, llm_available, resolve
from .parser import validate_sql_syntax
from .prompts import (ERROR_INTERPRETER_DESCRIPTION, ERROR_INTERPRETER_NAME, ERROR_INTERPRETER_PROMPT,
                      MODEL_VALIDATOR_DESCRIPTION, MODEL_VALIDATOR_NAME, MODEL_VALIDATOR_PROMPT, identity, render)
from .result import Message, Result

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _clean(text: str) -> str:
    return _ANSI.sub("", text or "").strip()


def _truthy(v) -> bool:
    return v.strip().lower() == "true" if isinstance(v, str) else bool(v)


def _system(prompt: str, state: dict, name: str, description: str) -> str:
    # ADK order: rendered instruction, then the agent identity line, joined by a blank line
    return render(prompt, state) + "\n\n" + identity(name, description)


def validate(sql: str, *, model=None, mode=None, api_key=None, api_base=None, timeout=None) -> Result:
    """Validate one Spark SQL query and return a Result.

    mode: "auto" (default; LLM if a model and key are available, else rules-only),
          "rules" (no network), or "llm" (require the LLM; errors if unavailable).
    Other settings fall back to QUERYGATE_* environment variables (see config.py).
    """
    s: Settings = resolve(model, mode, api_key, api_base, timeout)
    # Normalize the input the way the benchmark harness did: surrounding
    # whitespace and trailing semicolons removed. LLM verdicts were observed to
    # change with a single trailing newline, so every path sees the same text.
    sql = (sql or "").strip().rstrip(";").strip()
    lat, notice = {}, None
    use_llm = s.mode == "llm"
    if s.mode == "auto":
        ok, why = llm_available(s)
        use_llm = ok
        if not ok:
            notice = f"Running rules-only: {why}."
    elif s.mode == "llm":
        ok, why = llm_available(s)
        if not ok:
            return Result("error", stage=None, mode="llm", model=s.model, error=why)

    t0 = time.perf_counter()
    parsed = validate_sql_syntax(sql)
    lat["parser"] = (time.perf_counter() - t0) * 1000

    def finish(res: Result) -> Result:
        res.latency_ms = {**lat, "total": (time.perf_counter() - t0) * 1000}
        res.notice = res.notice or notice
        return res

    # ---- parse error ------------------------------------------------------
    if parsed["valid"] is False:
        pmsg = _clean(parsed["message"])
        if not use_llm:
            return finish(Result("invalid", [Message("parser", "invalid", pmsg)], stage="parser", mode="rules"))
        t1 = time.perf_counter()
        try:
            raw = llm.complete(_system(ERROR_INTERPRETER_PROMPT, {"sql_to_validate": sql, "error": parsed["message"]},
                                       ERROR_INTERPRETER_NAME, ERROR_INTERPRETER_DESCRIPTION), sql, s)
        except Exception as e:
            lat["llm"] = (time.perf_counter() - t1) * 1000
            return finish(_llm_failed(s, e, Result("invalid", [Message("parser", "invalid", pmsg)],
                                                   stage="parser", mode="rules")))
        lat["llm"] = (time.perf_counter() - t1) * 1000
        obj = llm.extract_json(raw)
        text = (obj or {}).get("summary") or pmsg
        return finish(Result("invalid", [Message("llm" if obj else "parser", "invalid", _clean(text))],
                             stage="error_interpreter", mode="llm", model=s.model, llm_called=True, raw=raw,
                             notice=None if obj else "LLM response was not valid JSON; showing the parser message."))

    # ---- deterministic rules ----------------------------------------------
    t1 = time.perf_counter()
    findings = rules.check(sql)
    lat["rules"] = (time.perf_counter() - t1) * 1000
    level, _ = rules.verdict(findings)
    if level == "invalid":
        msgs = [Message("rules", "invalid", f.message, f.rule) for f in findings if f.severity == "invalid"]
        return finish(Result("invalid", msgs, stage="rules", mode="llm" if use_llm else "rules",
                             model=s.model if use_llm else None))
    rule_warnings = [Message("rules", "warning", f.message, f.rule) for f in findings if f.severity == "warning"]
    rules_only = Result("warning" if rule_warnings else "valid", rule_warnings, stage="rules", mode="rules")
    if not use_llm:
        return finish(rules_only)

    # ---- model validator --------------------------------------------------
    t1 = time.perf_counter()
    try:
        raw = llm.complete(_system(MODEL_VALIDATOR_PROMPT, {"sql_to_validate": sql},
                                   MODEL_VALIDATOR_NAME, MODEL_VALIDATOR_DESCRIPTION), sql, s)
    except Exception as e:
        lat["llm"] = (time.perf_counter() - t1) * 1000
        return finish(_llm_failed(s, e, rules_only))
    lat["llm"] = (time.perf_counter() - t1) * 1000
    obj = llm.extract_json(raw)
    if obj is None or "isValidSQL" not in obj:
        failed = _llm_failed(s, ValueError("LLM response was not valid JSON with isValidSQL"), rules_only)
        failed.raw, failed.llm_called = raw, True
        return finish(failed)
    base = dict(stage="model_validator", mode="llm", model=s.model, llm_called=True, raw=raw)
    if not _truthy(obj["isValidSQL"]):
        return finish(Result("invalid", [Message("llm", "invalid", _clean(obj.get("summary") or "Invalid query."))],
                             **base))
    msgs = list(rule_warnings)
    if _truthy(obj.get("warning", False)):
        w = obj.get("warning_message") or obj.get("summary")
        tokens = [str(f.token).lower() for f in findings if f.severity == "warning"]
        duplicate = any(t and len(t) > 2 and t in (w or "").lower() for t in tokens)
        if w and not duplicate:
            msgs.append(Message("llm", "warning", _clean(w)))
    return finish(Result("warning" if msgs else "valid", msgs, **base))


def _llm_failed(s: Settings, exc: Exception, fallback: Result) -> Result:
    """LLM call failed: auto mode falls back to the rules/parser result with a
    notice; llm mode reports an error."""
    why = f"{type(exc).__name__}: {str(exc)[:300]}"
    if s.mode == "llm":
        return Result("error", fallback.messages, stage=fallback.stage, mode="llm", model=s.model,
                      llm_called=True, error=f"LLM call failed: {why}")
    fallback.notice = f"LLM call failed, showing rules-only result: {why}"
    return fallback
