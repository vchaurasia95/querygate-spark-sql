"""Run QueryGate over the benchmark queries, N runs per query.

  --impl v0.2   the current repo via api.validate()
  --impl v0.1   tag v0.1-baseline code (pass --code-dir, e.g. a git worktree)
                rebuilt as in the pilot (see gatekeeper_v01.py)

Writes <out>/gatekeeper.jsonl (one record per query x run), appending as it
goes so an interrupted run keeps its records. Retries 429/503 with backoff.
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


SRC = os.path.join(common.REPO, "src")


def _parse_text(text):
    """(isValidSQL, summary, output_format, output_error) from raw model text."""
    if SRC not in sys.path:
        sys.path.insert(0, SRC)
    from querygate_spark.llm import extract_json
    obj = extract_json(text)
    if obj is None or "isValidSQL" not in obj:
        return None, None, "output_error", "non-JSON response" if obj is None else "JSON missing isValidSQL"
    v = obj["isValidSQL"]
    v = v.strip().lower() == "true" if isinstance(v, str) else bool(v)
    return v, obj.get("summary"), "json", None


def _record_from_result(res):
    """Map a querygate_spark Result to the benchmark record schema."""
    lat = res.latency_ms or {}
    return {
        "isValidSQL": None if res.verdict == "error" else res.verdict != "invalid",
        "warning": res.verdict == "warning",
        "warnings": [m.text for m in res.messages if m.severity == "warning"],
        "suggestions": [m.suggestion for m in res.messages if m.severity == "warning" and m.suggestion],
        "summary": res.summary if res.messages else ("Query is syntactically valid Spark SQL." if res.verdict == "valid" else None),
        "stage": res.stage, "llm_called": res.llm_called,
        "rule_findings": [{"rule": m.rule, "severity": m.severity, "message": m.text}
                          for m in res.messages if m.source == "rules"],
        "latency_ms": {"parser": lat.get("parser"), "rules": lat.get("rules"), "llm": lat.get("llm"),
                       "suggest": lat.get("suggest"), "total": lat.get("total")},
        "raw_response": res.raw, "output_format": "json" if res.verdict != "error" else "exception",
        "output_error": res.error, "model": res.model,
    }


def get_validator(impl, code_dir, suggest=False):
    if impl in ("pkg", "v0.4"):
        # this checkout: the querygate_spark package (LiteLLM), LLM mode
        if SRC not in sys.path:
            sys.path.insert(0, SRC)
        from querygate_spark import validate

        def run_pkg(sql):
            res = validate(sql, mode="llm", suggest=suggest)
            if res.verdict == "error":
                raise RuntimeError(res.error or "validation error")  # lets run_with_retry back off on 429s
            return _record_from_result(res)
        return run_pkg, _parse_text
    if impl in ("v0.2", "v0.3"):
        # an older tag checked out as a worktree; its validate.py exposes api.validate (ADK)
        if not code_dir:
            sys.exit(f"--code-dir (a worktree of tag {impl}) is required; use --impl pkg for this checkout")
        root = os.path.abspath(code_dir)
        import importlib.util
        spec = importlib.util.spec_from_file_location("qg_validate_entry", os.path.join(root, "validate.py"))
        qv = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(qv)
        qv.load_package()
        from querygate.api import validate  # noqa: F401
        return validate, _parse_text
    if impl == "v0.1":
        if not code_dir:
            sys.exit("--code-dir is required for --impl v0.1")
        import gatekeeper_v01
        return gatekeeper_v01.make_validate(os.path.abspath(code_dir)), _parse_text
    if impl == "rules":
        # Ablation: the deterministic layer alone (SQLGlot parse + rules), no LLM.
        if SRC not in sys.path:
            sys.path.insert(0, SRC)
        from querygate_spark import rules
        from querygate_spark.parser import validate_sql_syntax

        def rules_only(sql):
            t0 = time.perf_counter()
            p = validate_sql_syntax(sql)
            findings = rules.check(sql) if p["valid"] is not False else []
            level, msgs = rules.verdict(findings)
            ms = (time.perf_counter() - t0) * 1000
            if p["valid"] is False:
                verdict, summary, stage = False, p["message"], "parser"
            elif level == "invalid":
                verdict, summary, stage = False, " ".join(msgs), "rules"
            else:
                verdict, summary, stage = True, "No deterministic finding.", "rules"
            warns = msgs if level == "warning" else []
            return {"isValidSQL": verdict, "warning": bool(verdict and warns), "warnings": warns,
                    "summary": summary, "stage": stage, "llm_called": False,
                    "rule_findings": [f.to_dict() for f in findings], "parser_valid": p["valid"],
                    "latency_ms": {"parser": None, "rules": ms, "llm": None, "total": ms},
                    "raw_response": None, "output_format": "rules", "output_error": None}
        return rules_only, _parse_text
    sys.exit(f"unknown impl {impl}")


def run_with_retry(fn, sql, parse, max_retries=6):
    delay = 10
    for attempt in range(max_retries + 1):
        try:
            r = fn(sql)
            if "isValidSQL" not in r:   # v0.1 wrapper returns raw text only
                v, s, fmt, err = parse(r.get("raw_response"))
                r.update(isValidSQL=v, summary=s, output_format=fmt, output_error=err)
            r["retries"] = attempt
            if "llm_called" in r:   # v0.3+ / rules-only report whether the LLM ran
                r["api_calls"] = attempt + (1 if r["llm_called"] else 0)
            else:
                r["api_calls"] = attempt + (0 if r.get("stage") is None else 1)
            return r
        except Exception as e:
            msg = str(e)
            transient = any(k in msg for k in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE"))
            if transient and attempt < max_retries:
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            return {"isValidSQL": None, "summary": None, "stage": None,
                    "parser_valid": None, "latency_ms": {"parser": None, "llm": None, "total": None},
                    "raw_response": None, "output_format": "exception",
                    "output_error": f"{type(e).__name__}: {msg[:500]}",
                    "retries": attempt, "api_calls": attempt}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--impl", required=True, choices=["v0.1", "v0.2", "v0.3", "v0.4", "pkg", "rules"])
    ap.add_argument("--code-dir")
    ap.add_argument("--split", default="all")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sleep", type=float, default=1.0)
    ap.add_argument("--suggest", action="store_true", help="--impl pkg only: also run the opt-in fix-suggester call")
    a = ap.parse_args()

    common.load_env_file()
    fn, parse = get_validator(a.impl, a.code_dir, suggest=a.suggest)
    if a.split in ("heldout3", "wrong_dev"):
        import wrong_answer_truth  # wrong-answer splits have their own loader
        queries = wrong_answer_truth.load_wrong_answer(a.split)
    else:
        queries = common.load_queries(a.split)
    os.makedirs(a.out, exist_ok=True)
    path = os.path.join(a.out, "gatekeeper.jsonl")
    done = set()
    if os.path.exists(path):
        done = {(r["id"], r["run"]) for r in common.read_jsonl(path)}
    with open(path, "a", encoding="utf-8") as f:
        for run in range(1, a.runs + 1):
            for q in queries:
                if (q["id"], run) in done:
                    continue
                r = run_with_retry(fn, q["sql"], parse)
                rec = {"id": q["id"], "split": q["split"], "impl": a.impl, "run": run,
                       "sql": q["sql"], "model": "gemini-2.5-flash", **r}
                f.write(json.dumps(rec, default=str) + "\n")
                f.flush()
                print(a.impl, run, q["id"], r["isValidSQL"], r.get("stage"),
                      r.get("output_error") or "", flush=True)
                time.sleep(a.sleep)
    env = common.environment({"impl": a.impl, "model": "gemini-2.5-flash", "runs": a.runs,
                              "split": a.split,
                              "generation_config": {"temperature": 0.0, "top_p": 0.9, "top_k": 1,
                                                    "response_mime_type": "application/json"}})
    with open(os.path.join(a.out, "environment.json"), "w", encoding="utf-8") as fh:
        json.dump(env, fh, indent=2)


if __name__ == "__main__":
    main()
