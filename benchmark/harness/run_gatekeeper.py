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


def get_validator(impl, code_dir):
    if impl == "v0.2":
        sys.path.insert(0, common.REPO)
        import validate as qv  # repo-root validate.py (loads the repo as a package)
        qv.load_package()
        from querygate.api import validate, _parse  # noqa: F401
        return validate, _parse
    if impl == "v0.1":
        if not code_dir:
            sys.exit("--code-dir is required for --impl v0.1")
        import gatekeeper_v01
        sys.path.insert(0, common.REPO)
        import validate as qv
        qv.load_package()
        from querygate.api import _parse   # same JSON parsing rules for both impls
        return gatekeeper_v01.make_validate(os.path.abspath(code_dir)), _parse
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
    ap.add_argument("--impl", required=True, choices=["v0.1", "v0.2"])
    ap.add_argument("--code-dir")
    ap.add_argument("--split", default="all")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sleep", type=float, default=1.0)
    a = ap.parse_args()

    common.load_env_file()
    fn, parse = get_validator(a.impl, a.code_dir)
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
