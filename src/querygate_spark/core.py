"""validate(): parser -> deterministic rules -> LLM, same logic as the
benchmarked ADK pipeline (v0.4), without ADK.

- SQLGlot ParseError: in LLM mode the error interpreter explains it; in rules
  mode the parser message is returned. Verdict: invalid.
- A certain ("invalid") rule finding short-circuits: no LLM call.
- Otherwise in LLM mode the model validator decides; rule warnings and the
  model's own warning are merged (the model's is dropped if it repeats a rule
  finding). In rules mode, rule warnings alone decide warning vs valid.

Suggested fixes (opt-in, 0.6): with suggest=True (or QUERYGATE_SUGGEST=1), a
warning from the model validator triggers a second, separate LLM call with the
fix-suggester prompt. Its answer goes in Message.suggestion and never changes
the verdict. The model validator prompt is unchanged; any "suggestion" it
returns is ignored.

Every Result carries a `trace`: one record per stage (config, input, parser,
rules, llm, suggest, merge, final) with timings and decisions, never secret values.
`querygate check -v` prints it. Known secret values are scrubbed from the trace,
the raw LLM response and the messages (see redact.py).
"""
from __future__ import annotations

import os
import re
import time

import sqlglot

from . import llm, redact, rules, schema_rules
from .config import Settings, key_source, llm_available, resolve, safe_url
from .parser import validate_sql_syntax
from .prompts import (ERROR_INTERPRETER_DESCRIPTION, ERROR_INTERPRETER_NAME, ERROR_INTERPRETER_PROMPT,
                      FIX_SUGGESTER_PROMPT, KEY_GUESSER_PROMPT, MODEL_VALIDATOR_DESCRIPTION, MODEL_VALIDATOR_NAME, MODEL_VALIDATOR_PROMPT,
                      identity, render)
from .result import EXIT_CODES, Message, Result
from .schema import resolve_schema

_ANSI = re.compile(r"\x1b\[[0-9;]*m")


def _clean(text: str) -> str:
    return _ANSI.sub("", text or "").strip()


def _truthy(v) -> bool:
    return v.strip().lower() == "true" if isinstance(v, str) else bool(v)


def _system(prompt: str, state: dict, name: str, description: str) -> str:
    # ADK order: rendered instruction, then the agent identity line, joined by a blank line
    return render(prompt, state) + "\n\n" + identity(name, description)


def validate(sql: str, *, model=None, mode=None, api_key=None, api_base=None, timeout=None, suggest=None,
             schema=None, infer_keys=None) -> Result:
    """Validate one Spark SQL query and return a Result.

    mode: "auto" (default; LLM if a model and key are available, else rules-only),
          "rules" (no network), or "llm" (require the LLM; errors if unavailable).
    suggest: True asks the LLM for a suggested fix when it raises a warning (one extra
          call per LLM warning; default False, env QUERYGATE_SUGGEST). The fix is in
          Message.suggestion, is not checked against any schema, and never changes the verdict.
    schema: tables, columns and keys for the schema rules (join fan-out, unknown column,
          unknown table) and for the LLM. A Schema, a dict, a path or list of paths (.sql DDL,
          .json, .yaml), or CREATE TABLE text; False turns it off. Default: QUERYGATE_SCHEMA,
          then querygate-schema.{sql,json,yaml,yml} in the current directory, then an active
          SparkSession's catalog (see schema.py). Without one, these rules do not run.
    infer_keys: True (LLM mode only) asks the LLM which columns identify a row of tables that
          have no key in the schema, or of every table when there is no schema, when a query
          aggregates over a join that reads one. The join_fanout rule then decides from those
          keys. One extra call for such queries; default False, env QUERYGATE_INFER_KEYS.
    Other settings fall back to QUERYGATE_* environment variables (see config.py).
    The returned Result.trace lists what each stage did (see module docstring).
    """
    s: Settings = resolve(model, mode, api_key, api_base, timeout, suggest=suggest)
    from .dotenv import last_load
    trace, lat, notice = [], {}, None

    # ---- config -------------------------------------------------------------
    src = key_source(s, explicit_api_key=api_key)
    use_llm, why = s.mode == "llm", ""
    if s.mode in ("auto", "llm"):
        ok, why = llm_available(s)
        use_llm = ok
        if s.mode == "auto" and not ok:
            notice = f"Running rules-only: {why}."
    reason = {"rules": "mode=rules requested",
              "llm": "mode=llm requested" + ("" if use_llm else f" but unavailable: {why}"),
              "auto": "LLM available" if use_llm else f"no LLM: {why}"}[s.mode]
    trace.append({"stage": "config", "env_file": last_load.get("path") or last_load.get("status"),
                  "env_file_status": last_load.get("status"), "env_keys_loaded": list(last_load.get("keys") or []),
                  "mode_requested": s.mode, "mode_used": "llm" if use_llm else "rules", "mode_reason": reason,
                  "model": s.model, "api_key_found": bool(src), "api_key_source": src,
                  "api_base": safe_url(s.api_base), "timeout_s": s.timeout,
                  "suggest": s.suggest and use_llm,
                  "suggest_reason": ("requested" if use_llm else "requested, but needs the LLM") if s.suggest
                  else "off (default; enable with suggest=True or QUERYGATE_SUGGEST=1)"})
    secrets = redact.collect(s.api_key or api_key)

    def finish(res: Result) -> Result:
        res.latency_ms = {**lat, "total": (time.perf_counter() - t0) * 1000}
        res.notice = res.notice or notice
        trace.append({"stage": "final", "verdict": res.verdict, "exit_code": EXIT_CODES[res.verdict],
                      "decided_by": res.stage, "llm_called": res.llm_called, "notice": res.notice,
                      "error": res.error})
        res.trace = redact.scrub(trace, secrets)
        res.raw = redact.scrub(res.raw, secrets)
        res.error = redact.scrub(res.error, secrets)
        res.notice = redact.scrub(res.notice, secrets)
        for m in res.messages:
            m.text = redact.scrub(m.text, secrets)
            m.suggestion = redact.scrub(m.suggestion, secrets)
        return res

    if s.mode == "llm" and not use_llm:
        t0 = time.perf_counter()
        return finish(Result("error", stage=None, mode="llm", model=s.model, error=why))

    # ---- input normalization -------------------------------------------------
    # Normalize the input the way the benchmark harness did: surrounding
    # whitespace and trailing semicolons removed. LLM verdicts were observed to
    # change with a single trailing newline, so every path sees the same text.
    raw_sql = sql or ""
    sql = raw_sql.strip().rstrip(";").strip()
    trace.append({"stage": "input", "chars_before": len(raw_sql), "chars_after": len(sql),
                  "normalized": raw_sql != sql})

    t0 = time.perf_counter()
    parsed = validate_sql_syntax(sql)
    lat["parser"] = (time.perf_counter() - t0) * 1000
    pstate = {True: "parsed", False: "parse error", None: "undecided (parser could not decide)"}[parsed["valid"]]
    trace.append({"stage": "parser", "result": pstate, "message": _clean(parsed["message"]) if parsed["valid"] is not True
                  else None, "ms": round(lat["parser"], 3)})

    # ---- parse error ------------------------------------------------------
    if parsed["valid"] is False:
        pmsg = _clean(parsed["message"])
        trace.append({"stage": "rules", "skipped": "parse error (rules need a parsed query)"})
        if not use_llm:
            trace.append({"stage": "llm", "skipped": "rules-only mode"})
            return finish(Result("invalid", [Message("parser", "invalid", pmsg)], stage="parser", mode="rules"))
        return finish(_call_llm("error_interpreter", s, sql, {"sql_to_validate": sql, "error": parsed["message"]},
                                [], [Message("parser", "invalid", pmsg)], trace, lat, secrets))

    # ---- deterministic rules ----------------------------------------------
    t1 = time.perf_counter()
    try:
        tree = sqlglot.parse_one(sql, read="spark")
    except Exception:
        tree = None
    findings = rules.check(sql, tree)
    schema_trace = []
    sch, tables, schema_note = _schema_stage(schema, tree, schema_trace)
    if sch is not None and tree is not None:
        findings += schema_rules.check(tree, sch)
    lat["rules"] = (time.perf_counter() - t1) * 1000
    level, _ = rules.verdict(findings)
    trace.append({"stage": "rules", "findings": [{"rule": f.rule, "severity": f.severity, "message": f.message}
                                                 for f in findings], "ms": round(lat["rules"], 3),
                  "short_circuit": level == "invalid"})
    trace += schema_trace
    if level == "invalid":
        trace.append({"stage": "llm", "skipped": "a certain rule finding decided the verdict (short-circuit)"})
        msgs = [Message("rules", "invalid", f.message, f.rule) for f in findings if f.severity == "invalid"]
        return finish(Result("invalid", msgs, stage="rules", mode="llm" if use_llm else "rules",
                             model=s.model if use_llm else None))
    rule_warnings = [Message("rules", "warning", f.message, f.rule) for f in findings if f.severity == "warning"]
    if not use_llm:
        trace.append({"stage": "llm", "skipped": f"rules-only mode ({reason})"})
        trace.append({"stage": "merge", "kept": [f"rules:{m.rule}" for m in rule_warnings], "dropped": []})
        return finish(Result("warning" if rule_warnings else "valid", rule_warnings, stage="rules", mode="rules"))
    guessed = None
    if infer_keys is None:
        infer_keys = os.environ.get("QUERYGATE_INFER_KEYS", "").strip().lower() in ("1", "true", "yes", "on")
    need = schema_rules.tables_needing_keys(tree, sch) if infer_keys and tree is not None else []
    if need:
        guesses = _guess_keys(s, sql, need, sch, trace, lat, schema_rules.referenced_tables(tree))
        if guesses:
            guessed = schema_rules.GuessedSchema(sch, guesses)
            have = {f.token for f in findings if f.rule == "join_fanout"}
            new = [f for f in schema_rules.check(tree, guessed, fanout_only=True)
                   if f.rule == "join_fanout" and f.token not in have]
            findings += new
            rule_warnings += [Message("rules", "warning", f.message, f.rule) for f in new]
    owns_fanout = schema_rules.covers_fanout(tree, guessed if guessed is not None else sch)
    return finish(_call_llm("model_validator", s, sql, {"sql_to_validate": sql}, findings, rule_warnings,
                            trace, lat, secrets, user_extra=schema_note, rule_owns_fanout=owns_fanout))


def _schema_stage(schema, tree, trace):
    """Resolve the schema and describe the referenced tables. Returns (schema, tables, llm_note)."""
    sch = resolve_schema(schema)
    if sch is None:
        trace.append({"stage": "schema", "source": None,
                      "note": "no schema (pass schema=, --schema, QUERYGATE_SCHEMA or querygate-schema.sql)"})
        return None, [], None
    tables = schema_rules.referenced_tables(tree) if tree is not None else []
    found = [t for t in tables if sch.lookup(t) is not None]
    trace.append({"stage": "schema", "source": sch.source, "tables": tables, "found": found,
                  "missing": [t for t in tables if t not in found]})
    desc = sch.describe(found)
    note = ("Schema of the tables this query reads (columns and unique keys):\n" + desc) if desc else None
    return sch, tables, note


def _guess_keys(s: Settings, sql: str, tables: list, sch, trace, lat, all_tables=None):
    """Optional LLM call (0.7): infer the keys of tables that have none in the schema, so the
    join_fanout rule can decide fan-out for them. The model states facts; it gives no verdict.
    Returns {table: [[col, ...], ...]} or None. Never raises."""
    rec = {"stage": "keys", "prompt": "key guesser", "model": s.model, "tables": list(tables)}
    trace.append(rec)
    lines = []
    for n in all_tables or tables:
        t = sch.lookup(n) if sch is not None else None
        cols = ", ".join(t.columns) if t is not None and t.columns else "columns not listed"
        if n in tables:
            what = "keys needed"
        else:
            what = "unique keys: " + ("; ".join("(" + ", ".join(sorted(k)) + ")" for k in t.keys)
                                      if t is not None and t.keys else "not known")
        lines.append(f"- {n} ({what}): {cols}")
    t1 = time.perf_counter()
    try:
        out = llm.complete_ex(KEY_GUESSER_PROMPT, f"{sql}\n\nTables:\n" + "\n".join(lines), s)
    except Exception as e:
        lat["keys"] = (time.perf_counter() - t1) * 1000
        rec.update(ms=round(lat["keys"], 1), error=f"{type(e).__name__}: {str(e)[:300]}")
        return None
    lat["keys"] = (time.perf_counter() - t1) * 1000
    obj, how = llm.extract_json_info(out["text"])
    keys = obj.get("keys") if isinstance(obj, dict) else None
    clean = {}
    if isinstance(keys, dict):
        for name, ks in keys.items():
            if isinstance(ks, list):
                clean[str(name)] = [[str(c) for c in k] for k in ks
                                    if isinstance(k, list) and k and all(isinstance(c, str) for c in k)]
    rec.update(ms=round(lat["keys"], 1), usage=out.get("usage"), json_parse=how or "failed", keys=clean,
               raw=out["text"])
    return clean or None


def _call_llm(which, s, sql, state, findings, base_msgs, trace, lat, secrets, user_extra=None,
              rule_owns_fanout=False) -> Result:
    """Call the model validator or error interpreter and build the Result.
    rule_owns_fanout: every table has known keys, so an LLM warning about join fan-out is
    dropped and the join_fanout rule's result stands."""
    if which == "error_interpreter":
        prompt, name, desc = ERROR_INTERPRETER_PROMPT, ERROR_INTERPRETER_NAME, ERROR_INTERPRETER_DESCRIPTION
    else:
        prompt, name, desc = MODEL_VALIDATOR_PROMPT, MODEL_VALIDATOR_NAME, MODEL_VALIDATOR_DESCRIPTION
    rec = {"stage": "llm", "prompt": which.replace("_", " "), "model": s.model}
    trace.append(rec)
    fallback_stage = "parser" if which == "error_interpreter" else "rules"
    fallback_verdict = "invalid" if which == "error_interpreter" else ("warning" if base_msgs else "valid")
    t1 = time.perf_counter()
    try:
        user = sql if not user_extra else f"{sql}\n\n{user_extra}"
        out = llm.complete_ex(_system(prompt, state, name, desc), user, s)
    except Exception as e:
        lat["llm"] = (time.perf_counter() - t1) * 1000
        rec.update(ms=round(lat["llm"], 1), error=f"{type(e).__name__}: {str(e)[:300]}")
        return _llm_failed(s, e, Result(fallback_verdict, list(base_msgs), stage=fallback_stage, mode="rules"))
    lat["llm"] = (time.perf_counter() - t1) * 1000
    raw = out["text"]
    obj, how = llm.extract_json_info(raw)
    rec.update(ms=round(lat["llm"], 1), usage=out.get("usage"), response_format=out.get("response_format"),
               json_parse=how or "failed", raw=raw)
    base = dict(stage=which, mode="llm", model=s.model, llm_called=True, raw=raw)

    if which == "error_interpreter":
        text = (obj or {}).get("summary") or base_msgs[0].text
        rec.update(verdict="invalid", summary=_clean(text))
        trace.append({"stage": "merge", "kept": ["llm:summary" if obj else "parser:message"], "dropped": []})
        return Result("invalid", [Message("llm" if obj else "parser", "invalid", _clean(text))], **base,
                      notice=None if obj else "LLM response was not valid JSON; showing the parser message.")

    if obj is None or "isValidSQL" not in obj:
        rec.update(verdict="unparseable")
        failed = _llm_failed(s, ValueError("LLM response was not valid JSON with isValidSQL"),
                             Result(fallback_verdict, list(base_msgs), stage="rules", mode="rules"))
        failed.raw, failed.llm_called = raw, True
        return failed
    if not _truthy(obj["isValidSQL"]):
        summary = _clean(obj.get("summary") or "Invalid query.")
        rec.update(verdict="invalid", summary=summary)
        trace.append({"stage": "merge", "kept": ["llm:summary"],
                      "dropped": [f"rules:{m.rule} (verdict is invalid)" for m in base_msgs]})
        return Result("invalid", [Message("llm", "invalid", summary)], **base)
    msgs, kept, dropped = list(base_msgs), [f"rules:{m.rule}" for m in base_msgs], []
    llm_warn = _truthy(obj.get("warning", False))
    # any "suggestion" from the detection call is ignored: fixes come only from the separate, opt-in call
    rec.update(verdict="warning" if llm_warn else "valid",
               warning=_clean(obj.get("warning_message") or "") if llm_warn else None,
               summary=_clean(obj.get("summary") or ""))
    llm_msg = None
    if llm_warn:
        w = obj.get("warning_message") or obj.get("summary")
        tokens = [str(f.token).lower() for f in findings if f.severity == "warning"]
        hit = next((t for t in tokens if t and len(t) > 2 and t in (w or "").lower()), None)
        if w and not hit and rule_owns_fanout and schema_rules.FANOUT_TEXT.search(w):
            dropped.append("llm:warning (join fan-out is decided by the join_fanout rule: "
                           "every table has known keys)")
        elif w and not hit:
            llm_msg = Message("llm", "warning", _clean(w))
            msgs.append(llm_msg)
            kept.append("llm:warning")
        elif w:
            dropped.append(f"llm:warning (repeats rule finding on '{hit}')")
    notice = None
    if llm_msg is not None and s.suggest:
        llm_msg.suggestion, notice = _suggest(s, sql, llm_msg.text, trace, lat)
    elif s.suggest:
        trace.append({"stage": "suggest", "skipped": "no LLM warning to fix"})
    trace.append({"stage": "merge", "kept": kept, "dropped": dropped})
    return Result("warning" if msgs else "valid", msgs, **base, notice=notice)


def _suggest(s: Settings, sql: str, warning: str, trace, lat):
    """Second, optional LLM call: a suggested fix for one LLM warning.
    Returns (suggestion or None, notice or None). Never raises, never changes the verdict."""
    rec = {"stage": "suggest", "prompt": "fix suggester", "model": s.model}
    trace.append(rec)
    t1 = time.perf_counter()
    try:
        out = llm.complete_ex(FIX_SUGGESTER_PROMPT, f"SQL:\n{sql}\n\nWarning:\n{warning}", s)
    except Exception as e:
        lat["suggest"] = (time.perf_counter() - t1) * 1000
        rec.update(ms=round(lat["suggest"], 1), error=f"{type(e).__name__}: {str(e)[:300]}")
        return None, f"Suggested-fix call failed, no suggestion shown: {type(e).__name__}"
    lat["suggest"] = (time.perf_counter() - t1) * 1000
    obj, how = llm.extract_json_info(out["text"])
    value = (obj or {}).get("suggestion")
    text = _clean(value) if isinstance(value, str) else ""
    suggestion = text if text and text.lower() not in ("null", "none") else None
    rec.update(ms=round(lat["suggest"], 1), usage=out.get("usage"), response_format=out.get("response_format"),
               json_parse=how or "failed", suggestion=suggestion, raw=out["text"])
    return suggestion, None


def _llm_failed(s: Settings, exc: Exception, fallback: Result) -> Result:
    """LLM call failed: auto mode falls back to the rules/parser result with a
    notice; llm mode reports an error."""
    why = f"{type(exc).__name__}: {str(exc)[:300]}"
    if s.mode == "llm":
        return Result("error", fallback.messages, stage=fallback.stage, mode="llm", model=s.model,
                      llm_called=True, error=f"LLM call failed: {why}")
    fallback.notice = f"LLM call failed, showing rules-only result: {why}"
    return fallback
