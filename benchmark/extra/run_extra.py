"""Run the extra1 query set (benchmark/extra/queries) for Spark ground truth or QueryGate.

    python benchmark/extra/run_extra.py truth --out benchmark/extra/results/spark-4.0.1.json
    python benchmark/extra/run_extra.py querygate --mode rules --runs 1 --out benchmark/extra/results/rules.json
    python benchmark/extra/run_extra.py querygate --mode llm --runs 3 --out benchmark/extra/results/rules-llm.json

`truth` needs Java 17+ and pyspark==4.0.1. `querygate --mode llm` needs
`pip install "querygate-spark[llm]"` and a provider key (run from the repo root so ./.env is loaded).
This set is separate from the frozen benchmark splits and is not read by harness/*.py.
"""
import argparse, glob, json, os, platform, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def load_queries():
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, "queries", "extra_*.sql"))):
        head, body = {}, []
        for line in open(path, encoding="utf-8"):
            if line.startswith("-- ") and ":" in line and not body:
                k, v = line[3:].split(":", 1)
                head[k.strip()] = v.strip()
            else:
                body.append(line)
        head["sql"] = "".join(body).strip()
        out.append(head)
    return out


# Small tables seeded so each bug changes the result: a customer without orders (3), an order with a
# NULL customer_id (13), an order with three items (10), a soft-deleted user, and a sale with quantity 0.
TABLES = {
    "customers": "SELECT * FROM VALUES (1,'ann'),(2,'bob'),(3,'cy') t(id,name)",
    "orders": """SELECT * FROM VALUES
        (10,1,1,50.0,'shipped',TIMESTAMP'2024-01-01 00:00:00'),
        (11,1,1,150.0,'pending',TIMESTAMP'2024-01-02 00:00:00'),
        (12,2,2,200.0,NULL,TIMESTAMP'2024-01-03 00:00:00'),
        (13,CAST(NULL AS INT),3,30.0,'shipped',TIMESTAMP'2024-01-04 00:00:00')
        t(order_id,customer_id,user_id,amount,status,ts)""",
    "order_items": "SELECT * FROM VALUES (10,1),(10,2),(10,3),(11,1),(12,1) t(order_id,item_id)",
    "events": "SELECT * FROM VALUES (1,1),(1,2),(2,1),(2,5) t(user_id,ts)",
    "users": "SELECT * FROM VALUES (1,CAST(NULL AS TIMESTAMP)),(2,TIMESTAMP'2024-02-01 00:00:00') t(id,deleted_at)",
    "sales": "SELECT * FROM VALUES (10.0,2),(5.0,0) t(amount,quantity)",
    "a": "SELECT * FROM VALUES (1),(2) t(id)",
    "b": "SELECT * FROM VALUES (1,true) t(id,flag)",
}

# What each silent-bug query evidently means to compute, to show the wrong answer.
REFERENCES = {
    "extra_01": "SELECT c.id, o.order_id FROM customers c LEFT JOIN orders o ON c.id = o.customer_id AND o.status = 'shipped'",
    "extra_02": "SELECT * FROM customers c WHERE NOT EXISTS (SELECT 1 FROM orders o WHERE o.customer_id = c.id)",
    "extra_03": "SELECT o.order_id, SUM(o.amount) AS total FROM orders o WHERE EXISTS (SELECT 1 FROM order_items oi WHERE oi.order_id = o.order_id) GROUP BY o.order_id",
    "extra_05": "SELECT * FROM users WHERE deleted_at IS NULL",
    "extra_08": "SELECT * FROM orders o RIGHT JOIN customers c ON o.customer_id = c.id AND o.amount > 100",
}


def truth(args):
    from pyspark.sql import SparkSession
    spark = (SparkSession.builder.master("local[1]").config("spark.ui.enabled", "false")
             .config("spark.sql.shuffle.partitions", "1").config("spark.sql.session.timeZone", "UTC").getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    tmp = tempfile.mkdtemp()
    for name, sql in TABLES.items():
        # stored as parquet so EXPLAIN plans them like real tables (inline VALUES would be constant-folded)
        spark.sql(sql).write.parquet(os.path.join(tmp, name))
        spark.read.parquet(os.path.join(tmp, name)).createOrReplaceTempView(name)

    def first_line(e):
        return str(e).strip().split("\n")[0][:300]

    def rows(sql):
        return [[str(v) if v is not None else None for v in r] for r in spark.sql(sql).collect()]

    recs = []
    for q in load_queries():
        rec = {"id": q["id"], "label": q["label"]}
        for ansi in ("true", "false"):
            spark.conf.set("spark.sql.ansi.enabled", ansi)
            plan = spark.sql("EXPLAIN " + q["sql"]).collect()[0][0]
            explain = "FAIL" if ("Exception" in plan or "Error occurred" in plan) else "OK"
            try:
                res = {"outcome": "OK", "rows": rows(q["sql"])}
            except Exception as e:  # noqa: BLE001
                msg = first_line(e)
                res = {"outcome": "ANALYSIS_FAIL" if "AnalysisException" in type(e).__name__ or msg.startswith(("[MISSING", "[UNSUPPORTED", "[UNRESOLVED")) else "RUNTIME_FAIL",
                       "error": msg}
            rec["ansi_" + ansi] = {"explain": explain, **res}
        if q["id"] in REFERENCES:
            spark.conf.set("spark.sql.ansi.enabled", "true")
            rec["reference_rows"] = rows(REFERENCES[q["id"]])
            rec["wrong_answer"] = rec["reference_rows"] != rec["ansi_true"].get("rows")
        recs.append(rec)
        print(rec["id"], rec["ansi_true"]["explain"], rec["ansi_true"]["outcome"], rec.get("wrong_answer", ""))
    env = {"spark": spark.version, "python": platform.python_version(), "tables": "parquet-backed temp views, see TABLES"}
    json.dump({"environment": env, "results": recs}, open(args.out, "w"), indent=1)


def querygate(args):
    import querygate_spark
    from querygate_spark import validate
    recs = []
    for run in range(1, args.runs + 1):
        for q in load_queries():
            r = validate(q["sql"], mode=args.mode)
            recs.append({"run": run, "id": q["id"], "label": q["label"], "verdict": r.verdict, "stage": r.stage,
                         "llm_called": r.llm_called, "model": r.model if r.llm_called else None,
                         "ms": round(r.latency_ms.get("total", 0), 1),
                         "messages": [[m.source, m.severity, m.rule, m.text] for m in r.messages], "error": r.error})
            print(run, q["id"], r.verdict, round(r.latency_ms.get("total", 0)), flush=True)
    env = {"querygate_spark": querygate_spark.__version__, "mode": args.mode, "runs": args.runs,
           "python": platform.python_version()}
    json.dump({"environment": env, "results": recs}, open(args.out, "w"), indent=1)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="cmd", required=True)
    t = sub.add_parser("truth"); t.add_argument("--out", required=True)
    g = sub.add_parser("querygate"); g.add_argument("--mode", default="rules", choices=["rules", "llm", "auto"])
    g.add_argument("--runs", type=int, default=1); g.add_argument("--out", required=True)
    a = p.parse_args()
    truth(a) if a.cmd == "truth" else querygate(a)
