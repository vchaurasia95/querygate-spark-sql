"""Score QueryGate versions against Spark ground truth and write report.md.

Per run, a verdict is one of: invalid (isValidSQL=false), warning (valid but
flagged as a runtime risk), valid, error (no parseable verdict). The
majority over the runs of a query decides (a 3-way tie is "tie").

Truth: a query is faulty if Spark 4.0.1 with ANSI on fails at parse,
analysis or runtime. "Runtime-only" = faulty but passes EXPLAIN (analysis +
optimizedPlan + executedPlan) with ANSI on, i.e. only fails at compute.

Outputs under benchmark/results/: <system dir>/summary.csv,
v0.3/message_pairs.md (+ key), v0.3/message_quality.jsonl, report.md.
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
SYSTEMS = {  # system -> result dirs holding its gatekeeper.jsonl
    "v0.1": ["v0.1-dev-pilot", "v0.1-heldout", "v0.1-heldout2"],
    "v0.2": ["v0.2", "v0.2-heldout2"],
    "v0.3": ["v0.3"],
    "rules-only": ["rules-only"],
}
SPLITS = {"heldout2": ("heldout2",), "dev60": ("dev", "heldout"),
          "dev": ("dev",), "heldout": ("heldout",)}
MARKERS = {
    "org.apache": re.compile(r"org\.apache"),
    "stack frame": re.compile(r"\n\s*at [\w$.<>]+\("),
    "SQLSTATE": re.compile(r"SQLSTATE"),
    "[ERROR_CLASS]": re.compile(r"\[[A-Z][A-Z0-9_]+(\.[A-Z0-9_]+)*\]"),
    "Caused by": re.compile(r"Caused by"),
}
PAIR_DISPLAY_CHARS = 1200


def pct(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def outcome(r):
    v = r.get("isValidSQL")
    if v is None:
        return "error"
    if v is False:
        return "invalid"
    return "warning" if r.get("warning") else "valid"


def majority(outs):
    c = Counter(outs).most_common()
    if not c:
        return None
    if len(c) > 1 and c[0][1] == c[1][1]:
        return "tie"
    return c[0][0]


def llm_called(r):
    if "llm_called" in r:
        return bool(r["llm_called"])
    return r.get("stage") is not None  # v0.1/v0.2 always call the LLM unless they crashed


def message(r):
    """What the user sees: the warnings for a warning verdict, else the summary."""
    if r.get("isValidSQL") and r.get("warning"):
        return " ".join(r.get("warnings") or [])
    return r.get("summary") or ""


def proxies(text, tokens):
    text = text or ""
    low = text.lower()
    found = [n for n, rx in MARKERS.items() if rx.search(text)]
    return {"chars": len(text), "names_fault_token": any(t in low for t in tokens) if tokens else None,
            "has_internal_markers": bool(found), "internal_markers": found}


def load():
    queries = {q["id"]: q for q in common.load_queries()}
    truth = {r["id"]: r for r in common.read_jsonl(os.path.join(R, "spark-4.0.1", "spark_truth.jsonl"))}
    runs = {}
    for sysname, dirs in SYSTEMS.items():
        by = defaultdict(list)
        for d in dirs:
            p = os.path.join(R, d, "gatekeeper.jsonl")
            if os.path.exists(p):
                for r in common.read_jsonl(p):
                    by[r["id"]].append(r)
        for v in by.values():
            v.sort(key=lambda r: r["run"])
        runs[sysname] = by
    return queries, truth, runs


def score_query(q, t, rs):
    on, off = t["ansi_on"], t["ansi_off"]
    faulty = on["outcome"] != "OK"
    outs = [outcome(r) for r in rs]
    maj = majority(outs)
    if not rs:
        res = ""
    elif maj in ("error", "tie"):
        res = maj
    elif faulty:
        res = {"invalid": "catch_invalid", "warning": "catch_warning", "valid": "miss"}[maj]
    else:
        res = {"invalid": "false_alarm", "warning": "noise", "valid": "correct_pass"}[maj]
    return {
        "id": q["id"], "split": q["split"], "category": q.get("category"),
        "failure_kind": q.get("failure_kind", ""),
        "spark_truth": "faulty" if faulty else "valid",
        "spark_ansi_on": on["outcome"], "spark_ansi_off": off["outcome"],
        "explain_ansi_on": "pass" if on.get("explain_ok") else "fail",
        "runtime_only": faulty and bool(on.get("explain_ok")),
        "explain_ms": round(on.get("explain_ms") or 0, 1),
        "runs": " ".join(outs), "majority": maj or "", "result": res,
        "flip": len(set(outs)) > 1,
        "stage": "/".join(sorted({r.get("stage") or "none" for r in rs})),
        "llm_skipped_runs": sum(not llm_called(r) for r in rs),
        "mean_latency_ms": round(statistics.mean([r["latency_ms"]["total"] for r in rs
                                                  if r.get("latency_ms", {}).get("total")] or [0])),
        "message_run1": message(rs[0]) if rs else "",
    }


def aggregate(rows, recs):
    ok_lat = [r["latency_ms"]["total"] for r in recs if r.get("isValidSQL") is not None
              and r.get("latency_ms", {}).get("total") is not None]
    gap = [r for r in rows if r["runtime_only"]]
    n = lambda key: sum(r["result"] == key for r in rows)  # noqa: E731
    return {
        "queries": len(rows), "faulty": sum(r["spark_truth"] == "faulty" for r in rows),
        "valid": sum(r["spark_truth"] == "valid" for r in rows),
        "catch_invalid": n("catch_invalid"), "catch_warning": n("catch_warning"), "miss": n("miss"),
        "false_alarm": n("false_alarm"), "noise": n("noise"), "crash": n("error") + n("tie"),
        "flips": sum(r["flip"] for r in rows),
        "gap_total": len(gap),
        "gap_invalid": sum(r["result"] == "catch_invalid" for r in gap),
        "gap_warning": sum(r["result"] == "catch_warning" for r in gap),
        "median_ms": pct(ok_lat, .5), "p95_ms": pct(ok_lat, .95),
        "explain_median_ms": pct([r["explain_ms"] for r in rows], .5),
        "no_llm_pct": 100.0 * sum(not llm_called(r) for r in recs) / len(recs) if recs else None,
        "median_ms_llm": pct([r["latency_ms"]["total"] for r in recs if llm_called(r)
                              and r.get("latency_ms", {}).get("total")], .5),
        "median_ms_no_llm": pct([r["latency_ms"]["total"] for r in recs if not llm_called(r)
                                 and r.get("latency_ms", {}).get("total") is not None], .5),
        "api_calls": sum(r.get("api_calls", 0) for r in recs),
        "runs": len(recs),
    }


def fmt(x, nd=0):
    if x is None:
        return "n/a"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def main():
    queries, truth, runs = load()
    scored, aggs = {}, {}
    for sysname, by in runs.items():
        for split, parts in SPLITS.items():
            qs = [q for q in queries.values() if q["split"] in parts]
            have = [q for q in qs if by.get(q["id"])]
            if len(have) < len(qs):
                continue  # system not run on this whole split
            rows = [score_query(q, truth[q["id"]], by[q["id"]]) for q in qs]
            recs = [r for q in qs for r in by[q["id"]]]
            scored[(sysname, split)] = rows
            aggs[(sysname, split)] = aggregate(rows, recs)
    for sysname in runs:
        rows = [r for split in ("dev", "heldout", "heldout2") for r in scored.get((sysname, split), [])]
        if rows:
            d = os.path.join(R, SYSTEMS[sysname][-1] if sysname != "v0.1" else "v0.1-heldout2")
            with open(os.path.join(d, "summary.csv"), "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
                w.writeheader()
                w.writerows(rows)

    # ---------------- message quality (faulty queries, run 1) and blind pairs ----------------
    msg_rows = []
    for qid, q in queries.items():
        if truth[qid]["ansi_on"]["outcome"] == "OK":
            continue
        toks = common.fault_tokens(q)
        sp = truth[qid]["ansi_on"].get("native_error") or ""
        row = {"id": qid, "split": q["split"], "spark_stage": truth[qid]["ansi_on"]["outcome"],
               "spark": proxies(sp, toks), "spark_message": sp}
        for s in ("v0.1", "v0.2", "v0.3"):
            rs = runs[s].get(qid)
            if rs:
                row[s] = proxies(message(rs[0]), toks)
                row[f"{s}_message"] = message(rs[0])
                row[f"{s}_outcome"] = outcome(rs[0])
        msg_rows.append(row)
    with open(os.path.join(R, "v0.3", "message_quality.jsonl"), "w", encoding="utf-8") as f:
        for r in msg_rows:
            f.write(json.dumps(r) + "\n")

    rng = random.Random(20261128 + 3)
    key, lines = {}, [
        "# Error message pairs (heldout2): blind clarity rating", "",
        "Each faulty heldout2 query has two messages about it: Spark's native error and QueryGate v0.3's",
        "message (its invalid summary, or its runtime warning). Rate how clearly each tells an end user",
        "(not a Spark expert) what is wrong or what could go wrong: 1 = unclear, 5 = very clear.",
        "Sides are randomized per pair; the key is in `message_pairs_key.json`. Do not open it until",
        "every pair is rated.", "",
        f"Messages longer than {PAIR_DISPLAY_CHARS} characters are cut, and the cut is marked.",
        "Spark's formatting may give away which side is which.", ""]

    def show(t):
        t = t if len(t) <= PAIR_DISPLAY_CHARS else t[:PAIR_DISPLAY_CHARS] + f"\n[... cut, {len(t)} chars total]"
        return "\n".join("    " + ln for ln in (t.splitlines() or [""]))

    i = 0
    for r in msg_rows:
        if r["split"] != "heldout2" or "v0.3_message" not in r:
            continue
        i += 1
        a_spark = rng.random() < 0.5
        a, b = (r["spark_message"], r["v0.3_message"]) if a_spark else (r["v0.3_message"], r["spark_message"])
        key[f"pair_{i:02d}"] = {"id": r["id"], "A": "spark" if a_spark else "querygate_v0.3",
                                "B": "querygate_v0.3" if a_spark else "spark",
                                "querygate_outcome": r["v0.3_outcome"]}
        lines += [f"## Pair {i:02d}", "", "Query:", "", "    " + queries[r["id"]]["sql"], "",
                  "**Message A**", "", show(a), "", "**Message B**", "", show(b), "",
                  "Clarity A (1-5): ___   Clarity B (1-5): ___", "", "---", ""]
    with open(os.path.join(R, "v0.3", "message_pairs.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    with open(os.path.join(R, "v0.3", "message_pairs_key.json"), "w", encoding="utf-8") as f:
        json.dump(key, f, indent=2)

    def mq(src, split_parts):
        xs = [r[src] for r in msg_rows if src in r and r["split"] in split_parts]
        if not xs:
            return None
        return {"n": len(xs), "median_chars": pct([x["chars"] for x in xs], .5),
                "names": sum(1 for x in xs if x["names_fault_token"]),
                "internal": sum(1 for x in xs if x["has_internal_markers"])}

    # ------------------------------------------------------------------ report
    out = ["# QueryGate benchmark report: v0.1 → v0.2 → v0.3 → v0.4", "",
           "Truth: Spark 4.0.1 (`local[1]`, one-row temp views), scored with ANSI on; ANSI off recorded too.",
           "QueryGate: gemini-2.5-flash, temperature 0, top_p 0.9, top_k 1, JSON output, 3 runs per query,",
           "majority verdict. v0.1 = tag `v0.1-baseline`, and v0.2 = tag `v0.2`, each run from a git worktree",
           "(v0.1 rebuilt with its intended generation config, see `harness/gatekeeper_v01.py`). v0.3 = this",
           "branch. rules-only = SQLGlot + the deterministic rule layer, no LLM (1 run; it is deterministic).",
           "",
           "Verdicts: **invalid** (isValidSQL=false), **warning** (valid, but flagged as a runtime risk), valid.",
           "Catch = faulty query flagged invalid or warning. False alarm = invalid on a query Spark runs (ANSI on).",
           "Noise = warning on a query Spark runs. Runtime-only = faulty but passes EXPLAIN with ANSI on.", ""]

    def table(split):
        hdr = ["| system | faulty | valid | catch (invalid) | catch (warning) | miss | false alarm | warning noise | "
               "crash/tie | flips | runtime-only flagged | no-LLM runs | median ms | p95 ms | EXPLAIN median ms |",
               "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
        rows = []
        for s in ("v0.1", "v0.2", "v0.3", "rules-only"):
            g = aggs.get((s, split))
            if not g:
                continue
            rows.append(f"| {s} | {g['faulty']} | {g['valid']} | {g['catch_invalid']} | {g['catch_warning']} | "
                        f"{g['miss']} | {g['false_alarm']} | {g['noise']} | {g['crash']} | {g['flips']} | "
                        f"{g['gap_invalid'] + g['gap_warning']}/{g['gap_total']} "
                        f"({g['gap_invalid']} inv + {g['gap_warning']} warn) | {fmt(g['no_llm_pct'], 0)}% | "
                        f"{fmt(g['median_ms'])} | {fmt(g['p95_ms'])} | {fmt(g['explain_median_ms'], 1)} |")
        return hdr + rows

    out += ["## heldout2 (40 queries, written before any v0.3 code)", ""] + table("heldout2")
    out += ["", "## dev60 (pilot dev + v0.2 held-out; used for v0.3 tuning)", ""] + table("dev60")
    out += ["", "### Older splits separately", "", "dev (30):", ""] + table("dev") + ["", "heldout (30):", ""] + table("heldout")

    # runtime gap detail on heldout2
    out += ["", "## Runtime-only gap on heldout2 (faulty, passes EXPLAIN, fails at compute)", "",
            "| id | failure kind | Spark ANSI off | v0.1 | v0.2 | v0.3 | rules-only |", "|---|---|---|---|---|---|---|"]
    by_id = {s: {r["id"]: r for r in scored.get((s, "heldout2"), [])} for s in SYSTEMS}
    for r in scored.get(("v0.3", "heldout2"), []):
        if r["runtime_only"]:
            out.append(f"| {r['id']} | {r['failure_kind']} | {r['spark_ansi_off']} | " + " | ".join(
                by_id[s].get(r["id"], {}).get("majority", "") for s in ("v0.1", "v0.2", "v0.3", "rules-only")) + " |")
    for kind in ("deterministic", "data_dependent"):
        line = f"- {kind}: "
        parts = []
        for s in ("v0.1", "v0.2", "v0.3", "rules-only"):
            rs = [r for r in by_id[s].values() if r["runtime_only"] and r["failure_kind"] == kind]
            if rs:
                parts.append(f"{s} {sum(r['result'].startswith('catch') for r in rs)}/{len(rs)}")
        out.append(line + ", ".join(parts))

    # categories
    out += ["", "## heldout2 by category (catches as invalid+warning / faulty; false alarms; noise)", "",
            "| category | n | " + " | ".join(SYSTEMS) + " |", "|---|---|" + "---|" * len(SYSTEMS)]
    cats = defaultdict(list)
    for r in scored.get(("v0.3", "heldout2"), []):
        cats[r["category"]].append(r["id"])
    for c in sorted(cats):
        ids = cats[c]
        cells = []
        for s in SYSTEMS:
            rs = [by_id[s][i] for i in ids if i in by_id[s]]
            if not rs:
                cells.append("")
                continue
            f_ = sum(r["spark_truth"] == "faulty" for r in rs)
            cat = sum(r["result"].startswith("catch") for r in rs)
            fa = sum(r["result"] == "false_alarm" for r in rs)
            nz = sum(r["result"] == "noise" for r in rs)
            cells.append(f"{cat}/{f_}" + (f", FA {fa}" if fa else "") + (f", noise {nz}" if nz else ""))
        out.append(f"| {c} | {len(ids)} | " + " | ".join(cells) + " |")

    # per query
    for split in ("heldout2", "dev60"):
        out += ["", f"## Per query: {split}", "",
                "| id | Spark on / off | EXPLAIN on | v0.1 | v0.2 | v0.3 runs | v0.3 | v0.3 stage |",
                "|---|---|---|---|---|---|---|---|"]
        b1 = {r["id"]: r for r in scored.get(("v0.1", split), [])}
        b2 = {r["id"]: r for r in scored.get(("v0.2", split), [])}
        for r in scored.get(("v0.3", split), []):
            out.append(f"| {r['id']} | {r['spark_ansi_on']} / {r['spark_ansi_off']} | {r['explain_ansi_on']} | "
                       f"{b1.get(r['id'], {}).get('result', '')} | {b2.get(r['id'], {}).get('result', '')} | "
                       f"{r['runs']} | {r['result']} | {r['stage']} |")

    # regressions and noise
    out += ["", "## Regressions (v0.2 right, v0.3 wrong)", ""]
    regs = []
    good = ("catch_invalid", "catch_warning", "correct_pass")
    for split in ("heldout2", "dev60"):
        b2 = {r["id"]: r for r in scored.get(("v0.2", split), [])}
        for r in scored.get(("v0.3", split), []):
            o = b2.get(r["id"])
            if o and o["result"] in good and r["result"] not in good:
                regs.append(f"- {split} / {r['id']}: v0.2 {o['result']}, v0.3 {r['result']} "
                            f"(Spark {r['spark_ansi_on']}). v0.3 message: {r['message_run1']}")
    out += regs or ["None."]
    out += ["", "## Warning noise (warnings on queries Spark runs with ANSI on)", ""]
    nz = [f"- {split} / {r['id']}: {r['message_run1']}" for split in ("heldout2", "dev60")
          for r in scored.get(("v0.3", split), []) if r["result"] == "noise"]
    out += nz or ["None."]

    out += ["", "## Message quality proxies (faulty queries, run 1)", "",
            "The QueryGate message is the summary for an invalid verdict, the warning text for a warning, and the",
            "summary otherwise (for a miss that is \"Query is syntactically valid ...\"). names token = mentions a",
            "`fault_token`; internal = contains " + ", ".join(f"`{m}`" for m in MARKERS) + ".", "",
            "| split | source | n | median chars | names token | internal markers |", "|---|---|---|---|---|---|"]
    for split, parts in (("heldout2", ("heldout2",)), ("dev60", ("dev", "heldout"))):
        for src in ("spark", "v0.1", "v0.2", "v0.3"):
            m = mq(src, parts)
            if m:
                out.append(f"| {split} | {src} | {m['n']} | {fmt(m['median_chars'])} | {m['names']}/{m['n']} | "
                           f"{m['internal']}/{m['n']} |")
    out += ["", "Blind pairs for rating: `v0.3/message_pairs.md` (key `v0.3/message_pairs_key.json`); the v0.2",
            "pairs from the previous round are in `v0.2/message_pairs.md`.", ""]

    mismatch = [f"- {qid}: header {q.get('expected_ansi_on')}, measured {truth[qid]['ansi_on']['outcome']}"
                for qid, q in sorted(queries.items())
                if q.get("expected_ansi_on") and q["expected_ansi_on"] != truth[qid]["ansi_on"]["outcome"]]
    out += ["## Header expectations vs measured Spark outcome (ANSI on)", ""] + (mismatch or ["All match."])
    calls = {f"{s}/{sp}": {"runs": g["runs"], "api_calls": g["api_calls"]} for (s, sp), g in aggs.items()
             if sp in ("heldout2", "dev60")}
    out += ["", "## API calls recorded in result files", "", "```", json.dumps(calls, indent=1), "```", ""]
    # v0.4 wrong-answer section (generated by summarize_wrong.py) and regression check
    for extra in (os.path.join(R, "v0.4-wrong", "report_v0.4.md"),
                  os.path.join(R, "v0.4-regression", "comparison.md"),
                  os.path.join(R, "baselines", "report_baselines.md")):
        if os.path.exists(extra):
            with open(extra, encoding="utf-8") as f:
                out += ["", f.read()]
    notes = os.path.join(R, "notes.md")
    if os.path.exists(notes):
        with open(notes, encoding="utf-8") as f:
            out += ["", f.read()]
    with open(os.path.join(R, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(out))


if __name__ == "__main__":
    main()
