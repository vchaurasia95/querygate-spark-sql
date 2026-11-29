"""Ground truth for the wrong-answer splits (heldout3, wrong_dev).

Every query has a reference query that answers what the SQL evidently means
(aliases, names, structure). With Spark 4.0.1 local[1], session time zone UTC,
and the toy data in queries/wrong_answer/data/schema.sql, each query and its
reference are run with ANSI on and off and their results compared:

  match             identical results -> measured "correct"
  differ            different results -> "faulty"
  query_error       the query fails (the reference does not) -> "faulty"
  nondeterministic  LIMIT without ORDER BY: the rows returned are not
                    guaranteed -> "faulty" (whatever this run returned)
  reference_error   the reference itself fails -> benchmark bug, reported

Rows are compared order-insensitively unless the header says ordered: yes.
Doubles are rounded to 9 significant digits.

Usage: python wrong_answer_truth.py [--split heldout3|wrong_dev|all] [--out DIR]
"""
import argparse
import datetime
import decimal
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

WA = os.path.join(common.QUERIES, "wrong_answer")
SPLIT_DIRS = {"heldout3": "heldout3", "wrong_dev": "dev"}
_HDR = re.compile(r"^--\s*([a-z_]+):\s?(.*)$")


def _read_sql(path):
    meta, body = {}, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            m = _HDR.match(line.rstrip("\n"))
            if m and not body:
                meta[m.group(1)] = m.group(2).strip()
            elif line.strip() and not line.lstrip().startswith("--"):
                body.append(line.strip())
    return meta, " ".join(body).rstrip(";")


def load_wrong_answer(split="all"):
    out = []
    for s, sub in SPLIT_DIRS.items():
        if split not in ("all", s):
            continue
        for path in sorted(glob.glob(os.path.join(WA, sub, "*.sql"))):
            meta, sql = _read_sql(path)
            _, ref = _read_sql(os.path.join(WA, sub, meta["reference"]))
            meta.update(sql=sql, reference_sql=ref, path=os.path.relpath(path, common.BENCH).replace("\\", "/"))
            out.append(meta)
    return out


def load_schema(spark):
    with open(os.path.join(WA, "data", "schema.sql"), encoding="utf-8") as f:
        text = "\n".join(l for l in f.read().splitlines() if not l.lstrip().startswith("--"))
    for stmt in [s.strip() for s in text.split(";") if s.strip()]:
        spark.sql(stmt)


def _norm(v):
    if isinstance(v, float):
        return float(f"{v:.9g}")
    if isinstance(v, decimal.Decimal):
        return float(f"{float(v):.9g}")
    if isinstance(v, (datetime.datetime, datetime.date)):
        return v.isoformat()
    if isinstance(v, (list, tuple)):
        return tuple(_norm(x) for x in v)
    if hasattr(v, "asDict"):
        return tuple(_norm(x) for x in v)
    return v


def _rows(spark, sql):
    return [tuple(_norm(x) for x in r) for r in spark.sql(sql).collect()]


def nondeterministic(sql):
    """LIMIT with no ORDER BY anywhere in the statement."""
    up = re.sub(r"'[^']*'", "''", sql.upper())
    return bool(re.search(r"\bLIMIT\b", up)) and not re.search(r"\bORDER\s+BY\b", up)


def judge(spark, q, ansi):
    spark.conf.set("spark.sql.ansi.enabled", "true" if ansi else "false")
    r = {"ansi": ansi}
    # Spark's own pre-execution check (analysis + optimizer + physical plan)
    try:
        qe = spark.sql(q["sql"])._jdf.queryExecution()
        qe.optimizedPlan()
        qe.executedPlan()
        r["explain_ok"] = True
    except Exception as e:
        r["explain_ok"] = False
        r["explain_error"] = str(e).splitlines()[0][:300]
    try:
        ref = _rows(spark, q["reference_sql"])
    except Exception as e:
        r.update(outcome="reference_error", error=str(e).splitlines()[0][:300])
        return r
    try:
        got = _rows(spark, q["sql"])
    except Exception as e:
        r.update(outcome="query_error", error=str(e).splitlines()[0][:300], reference_rows=len(ref))
        return r
    if q.get("ordered") == "yes":
        same = got == ref
    else:
        same = sorted(got, key=repr) == sorted(ref, key=repr)
    r.update(outcome="match" if same else "differ", query_rows=len(got), reference_rows=len(ref),
             query_sample=repr(got[:4])[:300], reference_sample=repr(ref[:4])[:300])
    if nondeterministic(q["sql"]):
        r["outcome"] = "nondeterministic"
        r["this_run"] = "match" if same else "differ"
    return r


def measured_label(j):
    return {"match": "correct", "differ": "faulty", "query_error": "faulty",
            "nondeterministic": "faulty"}.get(j["outcome"], "error")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="all")
    ap.add_argument("--out", default=os.path.join(common.RESULTS, "wrong-answer-truth"))
    a = ap.parse_args()
    import spark_truth
    spark = spark_truth.make_spark()
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    # The toy tables are inline VALUES relations. Spark's optimizer would fold
    # them into the plan (ConvertToLocalRelation) and evaluate expressions over
    # the data during EXPLAIN, which never happens with real tables. Exclude
    # that rule so the EXPLAIN check behaves as it would on stored tables.
    spark.conf.set("spark.sql.optimizer.excludedRules",
                   "org.apache.spark.sql.catalyst.optimizer.ConvertToLocalRelation")
    load_schema(spark)
    rows, problems = [], []
    for q in load_wrong_answer(a.split):
        on, off = judge(spark, q, True), judge(spark, q, False)
        rec = {k: q.get(k) for k in ("id", "split", "category", "label", "ordered", "fault", "evidence", "sql",
                                     "reference_sql")}
        rec.update(ansi_on=on, ansi_off=off, measured_on=measured_label(on), measured_off=measured_label(off))
        rows.append(rec)
        ok = rec["measured_on"] == q["label"]
        if not ok:
            problems.append(rec)
        print(f"{'OK ' if ok else 'BAD'} {q['split']:9s} {q['id']:30s} header={q['label']:7s} "
              f"on={on['outcome']:16s} off={off['outcome']:16s}", flush=True)
    os.makedirs(a.out, exist_ok=True)
    common.write_jsonl(os.path.join(a.out, "truth.jsonl"), rows)
    env = common.environment({"spark": spark.version,
                              "java": spark.sparkContext._jvm.System.getProperty("java.version"),
                              "session_time_zone": "UTC"})
    with open(os.path.join(a.out, "environment.json"), "w", encoding="utf-8") as f:
        json.dump(env, f, indent=2)
    print(f"\n{len(rows)} queries, {len(problems)} label mismatches")
    for p in problems:
        print("MISMATCH", p["id"], p["label"], p["ansi_on"])
    spark.stop()


if __name__ == "__main__":
    main()
