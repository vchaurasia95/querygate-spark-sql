"""Score QueryGate runs against Spark ground truth and write the reports.

Inputs (under benchmark/results/):
  spark-4.0.1/spark_truth.jsonl
  v0.1-dev-pilot/gatekeeper.jsonl   v0.1 on dev (copied from the pilot)
  v0.1-heldout/gatekeeper.jsonl     v0.1 on heldout
  v0.2/gatekeeper.jsonl             v0.2 on dev + heldout
Outputs:
  <run>/summary.csv                 per query
  v0.2/message_pairs.md             blind A/B table (Spark vs Gatekeeper) for rating
  v0.2/message_pairs_key.json       which side is which (keep closed while rating)
  report.md                         before/after tables and message-quality proxies
"""
import csv
import json
import os
import random
import re
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

R = common.RESULTS
RUNS = {  # (impl, split) -> run dir
    ("v0.1", "dev"): "v0.1-dev-pilot",
    ("v0.1", "heldout"): "v0.1-heldout",
    ("v0.2", "dev"): "v0.2",
    ("v0.2", "heldout"): "v0.2",
}
MARKERS = {
    "org.apache": re.compile(r"org\.apache"),
    "stack frame (at x.y()": re.compile(r"\n\s*at [\w$.<>]+\("),
    "SQLSTATE": re.compile(r"SQLSTATE"),
    "[ERROR_CLASS]": re.compile(r"\[[A-Z][A-Z0-9_]+(\.[A-Z0-9_]+)*\]"),
    "Caused by": re.compile(r"Caused by"),
}
PAIR_DISPLAY_CHARS = 1200


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def majority(vs):
    c = Counter(vs).most_common()
    if not c:
        return None
    if len(c) > 1 and c[0][1] == c[1][1]:
        return None
    return c[0][0]


def vlabel(v):
    return {True: "VALID", False: "FLAG", None: "ERR"}[v]


def proxies(text, tokens):
    text = text or ""
    low = text.lower()
    found = [name for name, rx in MARKERS.items() if rx.search(text)]
    return {"chars": len(text),
            "names_fault_token": any(t in low for t in tokens) if tokens else None,
            "internal_markers": found,
            "has_internal_markers": bool(found)}


def load():
    queries = {q["id"]: q for q in common.load_queries()}
    truth = {r["id"]: r for r in common.read_jsonl(os.path.join(R, "spark-4.0.1", "spark_truth.jsonl"))}
    gk = {}
    for (impl, split), d in RUNS.items():
        p = os.path.join(R, d, "gatekeeper.jsonl")
        if not os.path.exists(p):
            continue
        by = defaultdict(list)
        for r in common.read_jsonl(p):
            if r["split"] == split:
                by[r["id"]].append(r)
        for v in by.values():
            v.sort(key=lambda r: r["run"])
        gk[(impl, split)] = by
    return queries, truth, gk


def score(queries, truth, by, split):
    rows = []
    for qid, q in queries.items():
        if q["split"] != split:
            continue
        t = truth[qid]
        on, off = t["ansi_on"], t["ansi_off"]
        rs = by.get(qid, [])
        verdicts = [r.get("isValidSQL") for r in rs]
        maj = majority(verdicts)
        faulty = on["outcome"] != "OK"
        lat = [r["latency_ms"]["total"] for r in rs if r.get("latency_ms", {}).get("total")]
        rows.append({
            "id": qid, "split": split, "category": q.get("category"),
            "header_label": q.get("label"), "spark_truth": "faulty" if faulty else "valid",
            "spark_ansi_on": on["outcome"], "spark_ansi_off": off["outcome"],
            "explain_ansi_on": "pass" if on.get("explain_ok") else "fail",
            "explain_ansi_off": "pass" if off.get("explain_ok") else "fail",
            "explain_ms": round(on.get("explain_ms") or 0, 1),
            "parser": "/".join(sorted({str(r.get("parser_valid")) for r in rs})) or "",
            "stage": "/".join(sorted({r.get("stage") or "none" for r in rs})),
            **{f"run{i + 1}": vlabel(verdicts[i]) if i < len(verdicts) else "" for i in range(3)},
            "majority": vlabel(maj) if rs else "",
            "result": ("" if not rs else
                       "crash" if maj is None else
                       "catch" if faulty and maj is False else
                       "miss" if faulty and maj is True else
                       "false_alarm" if (not faulty) and maj is False else "correct_pass"),
            "flip": len(set(verdicts)) > 1,
            "errors": sum(1 for r in rs if r.get("output_error") or r.get("isValidSQL") is None),
            "mean_latency_ms": round(statistics.mean(lat)) if lat else None,
            "summary_run1": (rs[0].get("summary") or "") if rs else "",
        })
    return rows


def aggregate(rows, by):
    lat = [r["latency_ms"]["total"] for v in by.values() for r in v
           if r.get("latency_ms", {}).get("total") and r.get("isValidSQL") is not None]
    gap = [r for r in rows if r["spark_truth"] == "faulty" and r["explain_ansi_on"] == "pass"]
    return {
        "queries": len(rows),
        "faulty": sum(r["spark_truth"] == "faulty" for r in rows),
        "valid": sum(r["spark_truth"] == "valid" for r in rows),
        "catches": sum(r["result"] == "catch" for r in rows),
        "misses": sum(r["result"] == "miss" for r in rows),
        "false_alarms": sum(r["result"] == "false_alarm" for r in rows),
        "crashes": sum(r["result"] == "crash" for r in rows),
        "flips": sum(r["flip"] for r in rows),
        "error_records": sum(r["errors"] for r in rows),
        "gap_total": len(gap),
        "gap_caught": sum(r["result"] == "catch" for r in gap),
        "median_ms": pct(lat, .5), "p95_ms": pct(lat, .95),
        "explain_median_ms": pct([r["explain_ms"] for r in rows], .5),
        "api_calls": sum(r.get("api_calls", 0) for v in by.values() for r in v),
    }


def write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def fmt(x, nd=0):
    return "n/a" if x is None else (f"{x:.{nd}f}" if isinstance(x, float) else str(x))


def main():
    queries, truth, gk = load()
    scored, aggs = {}, {}
    for key, by in gk.items():
        scored[key] = score(queries, truth, by, key[1])
        aggs[key] = aggregate(scored[key], by)
    for d in sorted(set(RUNS.values())):
        rows = [r for (impl, split), d2 in RUNS.items() if d2 == d and (impl, split) in scored
                for r in scored[(impl, split)]]
        if rows:
            write_csv(os.path.join(R, d, "summary.csv"), rows)

    # ---- message quality (faulty queries; Spark ANSI-on native error vs Gatekeeper run 1) ----
    msg_rows = []
    for split in ("dev", "heldout"):
        for qid, q in queries.items():
            if q["split"] != split or truth[qid]["ansi_on"]["outcome"] == "OK":
                continue
            toks = common.fault_tokens(q)
            spark_msg = truth[qid]["ansi_on"].get("native_error") or ""
            row = {"id": qid, "split": split, "category": q.get("category"),
                   "spark_stage": truth[qid]["ansi_on"]["outcome"],
                   "spark": proxies(spark_msg, toks), "spark_message": spark_msg}
            for impl in ("v0.1", "v0.2"):
                rs = gk.get((impl, split), {}).get(qid, [])
                s = rs[0].get("summary") if rs else None
                row[impl] = proxies(s, toks) if s else None
                row[f"{impl}_message"] = s
            msg_rows.append(row)
    with open(os.path.join(R, "v0.2", "message_quality.jsonl"), "w", encoding="utf-8") as f:
        for r in msg_rows:
            f.write(json.dumps(r) + "\n")

    def mq(source, split=None):
        xs = [r[source] for r in msg_rows if r.get(source) and (split is None or r["split"] == split)]
        if not xs:
            return None
        return {"n": len(xs),
                "median_chars": pct([x["chars"] for x in xs], .5),
                "names_token": sum(1 for x in xs if x["names_fault_token"]),
                "internal": sum(1 for x in xs if x["has_internal_markers"])}

    # ---- blind pairs (v0.2 Gatekeeper vs Spark), randomized A/B ----
    rng = random.Random(20261128)
    key, lines = {}, [
        "# Error message pairs: blind clarity rating",
        "",
        "For each faulty query, two error messages explain the same problem. Rate how clearly each",
        "one tells an end user (not a Spark expert) what is wrong: 1 = unclear, 5 = very clear.",
        "Which side is Spark's own error and which is QueryGate's is randomized per row; the key is",
        "in `message_pairs_key.json`. Do not open it until you have rated every row.",
        "",
        f"Messages longer than {PAIR_DISPLAY_CHARS} characters are cut, and the cut is marked.",
        "Note: the formatting of Spark's errors can give away which side is which.",
        "",
    ]
    for i, r in enumerate([m for m in msg_rows if m.get("v0.2_message")], 1):
        a_is_spark = rng.random() < 0.5
        sp, gk2 = r["spark_message"], r["v0.2_message"]

        def show(t):
            t = t if len(t) <= PAIR_DISPLAY_CHARS else t[:PAIR_DISPLAY_CHARS] + f"\n[... cut, {len(t)} chars total]"
            return "\n".join("    " + line for line in t.splitlines())

        a, b = (sp, gk2) if a_is_spark else (gk2, sp)
        key[f"pair_{i:02d}"] = {"id": r["id"], "A": "spark" if a_is_spark else "querygate_v0.2",
                                "B": "querygate_v0.2" if a_is_spark else "spark"}
        lines += [f"## Pair {i:02d}", "", "Query:", "", "    " + queries[r["id"]]["sql"], "",
                  "**Message A**", "", show(a), "", "**Message B**", "", show(b), "",
                  "Clarity A (1-5): ___   Clarity B (1-5): ___", "", "---", ""]
    with open(os.path.join(R, "v0.2", "message_pairs.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(R, "v0.2", "message_pairs_key.json"), "w", encoding="utf-8") as f:
        json.dump(key, f, indent=2)

    # ---- report ----
    out = ["# QueryGate v0.1 vs v0.2: benchmark report", "",
           "Ground truth: Spark 4.0.1, `local[1]`, measured with ANSI on (scoring) and off.",
           "Gatekeeper: gemini-2.5-flash, temperature 0, top_p 0.9, top_k 1, JSON output, 3 runs per query,",
           "majority verdict. v0.1 = tag `v0.1-baseline` code rebuilt with its intended generation config",
           "(see `harness/gatekeeper_v01.py`). Catch gap = faulty queries that pass EXPLAIN with ANSI on.", ""]
    out += ["## Before / after", "",
            "| split | impl | faulty | valid | catches | misses | false alarms | crashes | flips | catch gap caught | median ms | p95 ms | EXPLAIN median ms |",
            "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for split in ("dev", "heldout"):
        for impl in ("v0.1", "v0.2"):
            g = aggs.get((impl, split))
            if not g:
                continue
            out.append(f"| {split} | {impl} | {g['faulty']} | {g['valid']} | {g['catches']} | {g['misses']} | "
                       f"{g['false_alarms']} | {g['crashes']} | {g['flips']} | {g['gap_caught']}/{g['gap_total']} | "
                       f"{fmt(g['median_ms'])} | {fmt(g['p95_ms'])} | {fmt(g['explain_median_ms'], 1)} |")
    out += ["", "## Held-out split by category", "",
            "| category | n | Spark faulty | v0.1 catch | v0.1 false alarm | v0.2 catch | v0.2 false alarm |",
            "|---|---|---|---|---|---|---|"]
    cats = defaultdict(list)
    for r in scored.get(("v0.2", "heldout"), []):
        cats[r["category"]].append(r["id"])
    v1 = {r["id"]: r for r in scored.get(("v0.1", "heldout"), [])}
    v2 = {r["id"]: r for r in scored.get(("v0.2", "heldout"), [])}
    for c in sorted(cats):
        ids = cats[c]
        out.append(f"| {c} | {len(ids)} | {sum(v2[i]['spark_truth'] == 'faulty' for i in ids)} | "
                   f"{sum(v1.get(i, {}).get('result') == 'catch' for i in ids)} | "
                   f"{sum(v1.get(i, {}).get('result') == 'false_alarm' for i in ids)} | "
                   f"{sum(v2[i]['result'] == 'catch' for i in ids)} | "
                   f"{sum(v2[i]['result'] == 'false_alarm' for i in ids)} |")
    out += ["", "## Per query", "",
            "| split | id | Spark on/off | EXPLAIN on | v0.1 runs | v0.1 | v0.2 runs | v0.2 |",
            "|---|---|---|---|---|---|---|---|"]
    for split in ("dev", "heldout"):
        a = {r["id"]: r for r in scored.get(("v0.1", split), [])}
        b = {r["id"]: r for r in scored.get(("v0.2", split), [])}
        for qid in sorted(b):
            x, y = a.get(qid, {}), b[qid]
            out.append(f"| {split} | {qid} | {y['spark_ansi_on']} / {y['spark_ansi_off']} | {y['explain_ansi_on']} | "
                       f"{x.get('run1', '')} {x.get('run2', '')} {x.get('run3', '')} | {x.get('result', '')} | "
                       f"{y['run1']} {y['run2']} {y['run3']} | {y['result']} |")
    out += ["", "## Regressions (v0.1 right, v0.2 wrong)", ""]
    regs = []
    for split in ("dev", "heldout"):
        a = {r["id"]: r for r in scored.get(("v0.1", split), [])}
        for r in scored.get(("v0.2", split), []):
            o = a.get(r["id"])
            if o and o["result"] in ("catch", "correct_pass") and r["result"] not in ("catch", "correct_pass"):
                regs.append(f"- {split} / {r['id']}: v0.1 {o['result']}, v0.2 {r['result']} "
                            f"(Spark {r['spark_ansi_on']}). v0.2 summary: {r['summary_run1']}")
    out += regs or ["None."]
    out += ["", "## Message quality proxies (faulty queries, run 1)", "",
            "Spark = native ANSI-on error text (stack traces included where PySpark passes them through).",
            "names token = mentions one of the query's `fault_token` values; internal = contains any of: "
            + ", ".join(f"`{m}`" for m in MARKERS) + ".", "",
            "| split | source | n | median chars | names token | internal markers |", "|---|---|---|---|---|---|"]
    for split in ("dev", "heldout", None):
        for src in ("spark", "v0.1", "v0.2"):
            m = mq(src, split)
            if m:
                out.append(f"| {split or 'all'} | {src} | {m['n']} | {fmt(m['median_chars'])} | "
                           f"{m['names_token']}/{m['n']} | {m['internal']}/{m['n']} |")
    out += ["", "Blind pairs for human rating: `v0.2/message_pairs.md` (key: `v0.2/message_pairs_key.json`).", ""]
    mismatch = [f"- {qid}: header {q.get('expected_ansi_on')}, measured {truth[qid]['ansi_on']['outcome']}"
                for qid, q in sorted(queries.items())
                if q.get("expected_ansi_on") and q["expected_ansi_on"] != truth[qid]["ansi_on"]["outcome"]]
    out += ["## Header expectations vs measured Spark outcome (ANSI on)", ""] + (mismatch or ["All match."])
    calls = {f"{i}/{s}": g["api_calls"] for (i, s), g in aggs.items()}
    out += ["", "## API calls recorded in result files", "", "```", json.dumps(calls, indent=1), "```", ""]
    notes = os.path.join(R, "notes.md")  # hand-written findings and decisions, appended verbatim
    if os.path.exists(notes):
        with open(notes, encoding="utf-8") as f:
            out += ["", f.read()]
    with open(os.path.join(R, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    print("\n".join(out))


if __name__ == "__main__":
    main()
