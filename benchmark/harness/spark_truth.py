"""Spark ground truth for every benchmark query, with ANSI on and off.

Per query and mode: parse, explain (analysis + optimizedPlan + executedPlan,
i.e. all pre-compute work including constant folding), execute (collect),
the first failing stage as the outcome, and Spark's full native error text.

Usage: python spark_truth.py --out <dir> [--split all|dev|heldout]
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402


def _prepare_env():
    """Make a local Spark start on Windows boxes with stale settings."""
    import importlib.util
    os.environ["SPARK_HOME"] = os.path.dirname(importlib.util.find_spec("pyspark").origin)
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    extra = []
    if os.environ.get("JAVA_HOME"):
        extra.append(os.path.join(os.environ["JAVA_HOME"], "bin"))
    if os.name == "nt":
        root = os.environ.get("SystemRoot", r"C:\Windows")
        extra += [os.path.join(root, "System32"), root]
    os.environ["PATH"] = os.pathsep.join(extra + [os.environ.get("PATH", "")])


VIEWS = {
    "users": ("id INT, name STRING, age INT, user_id INT", [(1, "alice", 40, 1)]),
    "orders": ("id INT, order_id INT, customer_id INT, amount DOUBLE", [(1, 10, 1, 5.0)]),
    "customers": ("customer_id INT, name STRING", [(1, "acme")]),
    "prod": ("id INT, name STRING, price DOUBLE", [(1, "widget", 9.99)]),
}


def make_spark():
    _prepare_env()
    import datetime
    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master("local[1]").appName("querygate-truth")
             .config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1")
             .getOrCreate())
    spark.sparkContext.setLogLevel("OFF")
    for name, (schema, rows) in VIEWS.items():
        spark.createDataFrame(rows, schema).createOrReplaceTempView(name)
    spark.createDataFrame(
        [(1, 1, "2025-13-45 10:00", "order 123 shipped", "twelve", "x,y",
          datetime.datetime(2025, 7, 14, 10, 0, 0))],
        "event_id INT, user_id INT, ts_str STRING, payload STRING, amount_str STRING, "
        "tags STRING, created_at TIMESTAMP").createOrReplaceTempView("events")
    # heldout2: one row whose values trigger data-dependent runtime faults
    # ('abc' in a numeric string, zero divisor, INT max, 1-element array with
    # an out-of-range index, dd/MM/yyyy date string).
    spark.createDataFrame(
        [(1, "abc 12", "abc", 10.0, 0, 2147483647, [1], 5, "31/12/2025",
          datetime.datetime(2025, 7, 14, 10, 0, 0))],
        "pay_id INT, note STRING, amount_str STRING, total DOUBLE, divisor INT, qty INT, "
        "items ARRAY<INT>, pos INT, created_str STRING, created_ts TIMESTAMP"
    ).createOrReplaceTempView("payments")
    return spark


MAX_NATIVE = 20000  # Py4J errors carry full Java stack traces; cap storage size


def native_message(e):
    """The error text a Spark user sees: the exception message. For errors
    PySpark does not convert (Py4JJavaError) this includes the Java stack
    trace, exactly as it appears in driver logs."""
    msg = getattr(e, "getMessage", None)
    try:
        text = msg() if callable(msg) else str(e)
    except Exception:
        text = str(e)
    text = (text or str(e)).strip()
    if len(text) > MAX_NATIVE:
        text = text[:MAX_NATIVE] + f"\n...[truncated, {len(text)} chars total]"
    return text


def error_class(e):
    for attr in ("getCondition", "getErrorClass"):
        f = getattr(e, attr, None)
        try:
            if callable(f) and f():
                return f()
        except Exception:
            pass
    return type(e).__name__


def run_one(spark, parser, sql, ansi):
    spark.conf.set("spark.sql.ansi.enabled", "true" if ansi else "false")
    r = {"ansi": ansi}
    t0 = time.perf_counter()
    try:
        parser.parsePlan(sql)
        r["parse_ok"] = True
    except Exception as e:
        r.update(parse_ok=False, outcome="PARSE_FAIL", explain_ok=False,
                 error_class=error_class(e), native_error=native_message(e))
        r["parse_ms"] = (time.perf_counter() - t0) * 1000
        return r
    r["parse_ms"] = (time.perf_counter() - t0) * 1000

    is_ddl = sql.lstrip().upper().startswith(("ALTER", "CREATE", "DROP", "INSERT"))
    if is_ddl:
        # Do not execute DDL against the temp views; plan it via EXPLAIN text.
        t0 = time.perf_counter()
        txt = spark.sql("EXPLAIN " + sql).collect()[0][0]
        r["explain_ms"] = (time.perf_counter() - t0) * 1000
        r["explain_ok"] = "Error occurred during query planning" not in txt
        if not r["explain_ok"]:
            r["explain_error"] = txt.strip()
        r["outcome"] = "OK"
        r["execution"] = "skipped (DDL on temp view)"
        return r

    t0 = time.perf_counter()
    try:
        df = spark.sql(sql)  # analysis
    except Exception as e:
        r["explain_ms"] = (time.perf_counter() - t0) * 1000
        r.update(explain_ok=False, outcome="ANALYSIS_FAIL",
                 error_class=error_class(e), native_error=native_message(e))
        return r
    try:
        qe = df._jdf.queryExecution()
        qe.optimizedPlan()   # optimizer incl. constant folding
        qe.executedPlan()    # physical planning
        r["explain_ok"] = True
    except Exception as e:
        r["explain_ok"] = False
        r["explain_error"] = native_message(e)
    r["explain_ms"] = (time.perf_counter() - t0) * 1000

    t0 = time.perf_counter()
    try:
        rows = spark.sql(sql).collect()
        r["outcome"] = "OK"
        r["result"] = str(rows)[:200]
    except Exception as e:
        r.update(outcome="RUNTIME_FAIL", error_class=error_class(e),
                 native_error=native_message(e))
    r["execute_ms"] = (time.perf_counter() - t0) * 1000
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(common.RESULTS, "spark-4.0.1"))
    ap.add_argument("--split", default="all")
    a = ap.parse_args()
    queries = common.load_queries(a.split)
    spark = make_spark()
    parser = spark._jsparkSession.sessionState().sqlParser()
    for ansi in (True, False):  # warm-up
        run_one(spark, parser, "SELECT id FROM users", ansi)
    rows = []
    for q in queries:
        rec = {k: q.get(k) for k in ("id", "split", "category", "label", "sql",
                                     "expected_ansi_on", "expected_ansi_off")}
        rec["ansi_on"] = run_one(spark, parser, q["sql"], True)
        rec["ansi_off"] = run_one(spark, parser, q["sql"], False)
        rows.append(rec)
        print(f"{q['id']:28s} on={rec['ansi_on']['outcome']:14s} off={rec['ansi_off']['outcome']:14s} "
              f"explain_on={rec['ansi_on']['explain_ok']}", flush=True)
    os.makedirs(a.out, exist_ok=True)
    common.write_jsonl(os.path.join(a.out, "spark_truth.jsonl"), rows)
    env = common.environment({
        "spark": spark.version,
        "java": spark.sparkContext._jvm.System.getProperty("java.version"),
        "spark_conf": {"master": "local[1]", "spark.ui.enabled": "false",
                       "spark.sql.shuffle.partitions": "1"},
    })
    with open(os.path.join(a.out, "environment.json"), "w", encoding="utf-8") as f:
        json.dump(env, f, indent=2)
    spark.stop()


if __name__ == "__main__":
    main()
