"""Run the external baselines on every frozen split (see baselines/SCORING.md).

  python run_baselines.py sqlfluff    # deterministic, 1 run
  python run_baselines.py sqlsure     # deterministic, 1 run
  python run_baselines.py plain_llm   # gemini-2.5-flash, 3 runs, generic prompt

Raw outputs go to results/baselines/<tool>/records.jsonl (one record per query x run).
The verdict mapping is applied later, in summarize_baselines.py.
"""
import concurrent.futures as cf
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402
import wrong_answer_truth  # noqa: E402

OUT = os.path.join(common.RESULTS, "baselines")
BASE = os.path.join(common.BENCH, "baselines")


def all_queries():
    qs = [dict(q) for q in common.load_queries()]
    qs += [dict(q) for q in wrong_answer_truth.load_wrong_answer("all")]
    return qs


def write(tool, rows, env):
    d = os.path.join(OUT, tool)
    os.makedirs(d, exist_ok=True)
    common.write_jsonl(os.path.join(d, "records.jsonl"), rows)
    with open(os.path.join(d, "environment.json"), "w", encoding="utf-8") as f:
        json.dump(common.environment(env), f, indent=2)


def run_sqlfluff(qs):
    import sqlfluff
    from importlib.metadata import version
    rows = []
    for q in qs:
        t0 = time.perf_counter()
        try:
            res = sqlfluff.lint(q["sql"] + "\n", dialect="sparksql")
            err = None
        except Exception as e:
            res, err = [], f"{type(e).__name__}: {e}"[:300]
        ms = (time.perf_counter() - t0) * 1000
        rows.append({"id": q["id"], "split": q["split"], "run": 1, "latency_ms": ms, "error": err,
                     "violations": [{"code": v.get("code"), "description": v.get("description"),
                                     "line": v.get("start_line_no", v.get("line_no"))} for v in res]})
        print("sqlfluff", q["id"], sorted({v["code"] for v in rows[-1]["violations"]}), flush=True)
    write("sqlfluff", rows, {"tool": "sqlfluff", "sqlfluff": version("sqlfluff"), "dialect": "sparksql"})


def run_sqlsure(qs):
    from importlib.metadata import version
    from sqlsure import SemanticModel, check
    models = {name: SemanticModel.from_dict(json.load(open(os.path.join(BASE, "sqlsure", f"{name}.json"))))
              for name in ("model_benchmark", "model_wrong_answer")}
    rows = []
    for q in qs:
        model_name = "model_wrong_answer" if q["split"] in ("heldout3", "wrong_dev") else "model_benchmark"
        t0 = time.perf_counter()
        try:
            vs = [v.to_dict() for v in check(q["sql"], models[model_name], dialect="spark")]
            err = None
        except Exception as e:
            vs, err = [], f"{type(e).__name__}: {e}"[:300]
        ms = (time.perf_counter() - t0) * 1000
        rows.append({"id": q["id"], "split": q["split"], "run": 1, "model": model_name,
                     "latency_ms": ms, "error": err, "violations": vs})
        print("sqlsure", q["id"], [(v["rule"], v["severity"]) for v in vs], err or "", flush=True)
    write("sqlsure", rows, {"tool": "sqlsure", "sqlsure": version("sqlsure"), "dialect": "spark"})


def run_plain_llm(qs, runs=3, workers=4):
    from google import genai
    from google.genai import types
    common.load_env_file()
    # google-genai 3.x defaults to API v1, which rejects JSON mode; v1beta supports it
    client = genai.Client(http_options=types.HttpOptions(api_version="v1beta"))
    prompt = open(os.path.join(BASE, "plain_llm_prompt.txt"), encoding="utf-8").read()
    cfg = types.GenerateContentConfig(temperature=0.0, top_p=0.9, top_k=1, response_mime_type="application/json")

    def one(q, run):
        delay, attempt = 10, 0
        while True:
            t0 = time.perf_counter()
            try:
                resp = client.models.generate_content(model="gemini-2.5-flash", contents=prompt + q["sql"], config=cfg)
                text = resp.text or ""
                ms = (time.perf_counter() - t0) * 1000
                try:
                    obj = json.loads(text)
                    verdict = str(obj.get("verdict", "")).strip().lower()
                    reason = obj.get("reason")
                except Exception:
                    verdict, reason = "", None
                if verdict not in ("invalid", "warning", "valid"):
                    verdict = "error"
                return {"id": q["id"], "split": q["split"], "run": run, "verdict": verdict, "reason": reason,
                        "raw_response": text, "latency_ms": ms, "retries": attempt, "api_calls": attempt + 1}
            except Exception as e:
                msg = str(e)
                if any(k in msg for k in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE")) and attempt < 6:
                    time.sleep(delay); delay = min(delay * 2, 120); attempt += 1
                    continue
                return {"id": q["id"], "split": q["split"], "run": run, "verdict": "error", "reason": None,
                        "raw_response": None, "latency_ms": None, "retries": attempt, "api_calls": attempt,
                        "error": f"{type(e).__name__}: {msg[:300]}"}

    jobs = [(q, r) for r in range(1, runs + 1) for q in qs]
    rows = []
    with cf.ThreadPoolExecutor(max_workers=workers) as ex:
        for res in ex.map(lambda a: one(*a), jobs):
            rows.append(res)
            print("plain_llm", res["run"], res["id"], res["verdict"], flush=True)
    write("plain_llm", rows, {"tool": "plain_llm", "model": "gemini-2.5-flash", "runs": runs,
                              "generation_config": {"temperature": 0.0, "top_p": 0.9, "top_k": 1,
                                                    "response_mime_type": "application/json"},
                              "prompt_file": "baselines/plain_llm_prompt.txt"})


if __name__ == "__main__":
    tool = sys.argv[1]
    qs = all_queries()
    {"sqlfluff": run_sqlfluff, "sqlsure": run_sqlsure, "plain_llm": run_plain_llm}[tool](qs)
