"""Score the external baselines next to QueryGate on every frozen split.

  python summarize_baselines.py --sheet   right-reason sheet for baseline flags on heldout3
  python summarize_baselines.py           tables -> results/baselines/report_baselines.md

Mapping per baselines/SCORING.md (plus the clarification recorded there).
"""
import argparse
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

R = common.RESULTS
B = os.path.join(R, "baselines")
CORRECTNESS = {f"AM0{i}" for i in range(1, 10)} | {f"RF0{i}" for i in range(1, 8)} | {"CV05", "AL04", "AL08", "ST11"}
PARSE = {"PRS", "LXR"}
SPLITS = ["dev", "heldout", "heldout2", "heldout3", "wrong_dev"]
SYSTEMS = ["Spark EXPLAIN", "SQLFluff (correctness)", "SQLFluff (all rules)", "sqlsure", "plain LLM",
           "rules-only", "v0.3", "v0.4"]


def read(p):
    return common.read_jsonl(p) if os.path.exists(p) else []


def load_truth():
    t = {}
    for r in read(os.path.join(R, "spark-4.0.1", "spark_truth.jsonl")):
        t[r["id"]] = {"split": r["split"], "faulty": r["ansi_on"]["outcome"] != "OK",
                      "explain_ok": bool(r["ansi_on"].get("explain_ok")), "runs_fine": r["ansi_on"]["outcome"] != "RUNTIME_FAIL",
                      "category": r.get("category"), "sql": r["sql"], "fault": ""}
    for r in read(os.path.join(R, "wrong-answer-truth", "truth.jsonl")):
        t[r["id"]] = {"split": r["split"], "faulty": r["measured_on"] == "faulty",
                      "explain_ok": bool(r["ansi_on"].get("explain_ok")),
                      "runs_fine": r["ansi_on"]["outcome"] != "query_error",
                      "category": r["category"], "sql": r["sql"], "fault": r.get("fault") or ""}
    return t


# ---------------------------------------------------------------- verdicts per system
def qg_outcome(r):
    v = r.get("isValidSQL")
    if v is None:
        return "error"
    return "invalid" if v is False else ("warning" if r.get("warning") else "valid")


def qg_message(r):
    if qg_outcome(r) == "warning":
        return " || ".join(r.get("warnings") or [])
    return r.get("summary") or ""


def load_systems(truth):
    """-> {system: {id: [ {verdict, message, latency_ms, extra} per run ]}}"""
    S = {s: defaultdict(list) for s in SYSTEMS}
    for qid, t in truth.items():
        S["Spark EXPLAIN"][qid].append({"verdict": "valid" if t["explain_ok"] else "invalid", "message": "",
                                        "latency_ms": None})
    for r in read(os.path.join(B, "sqlfluff", "records.jsonl")):
        codes = [v["code"] for v in r["violations"]]
        descs = {v["code"]: v["description"] for v in r["violations"]}
        parse = any(c in PARSE for c in codes)
        corr = sorted({c for c in codes if c in CORRECTNESS})
        allc = sorted(set(codes))
        S["SQLFluff (correctness)"][r["id"]].append({
            "verdict": "invalid" if parse else ("warning" if corr else "valid"),
            "message": "; ".join(f"{c}: {descs[c]}" for c in (corr if not parse else [c for c in codes if c in PARSE])),
            "latency_ms": r["latency_ms"], "codes": corr})
        S["SQLFluff (all rules)"][r["id"]].append({
            "verdict": "invalid" if parse else ("warning" if allc else "valid"),
            "message": "; ".join(f"{c}: {descs[c]}" for c in allc), "latency_ms": r["latency_ms"], "codes": allc})
    for r in read(os.path.join(B, "sqlsure", "records.jsonl")):
        if r["error"]:
            verdict, msg, state = "valid", "", "could_not_analyse"
        else:
            cant = [v for v in r["violations"] if v["rule"] == "UNDECLARED_JOIN"
                    or (v["rule"] == "CROSS_JOIN" and v["severity"] == "warning")]
            real = [v for v in r["violations"] if v not in cant and v["severity"] != "policy"]
            if any(v["severity"] == "error" for v in real):
                verdict = "invalid"
            elif real:
                verdict = "warning"
            else:
                verdict = "valid"
            state = "cant_verify" if (cant and verdict == "valid") else ""
            msg = "; ".join(f"{v['rule']}({v['severity']}): {v['message']}" for v in real)
        S["sqlsure"][r["id"]].append({"verdict": verdict, "message": msg, "latency_ms": r["latency_ms"],
                                      "state": state})
    for r in read(os.path.join(B, "plain_llm", "records.jsonl")):
        S["plain LLM"][r["id"]].append({"verdict": r["verdict"] if r["verdict"] != "error" else "error",
                                        "message": r.get("reason") or "", "latency_ms": r.get("latency_ms"),
                                        "run": r["run"]})
    qg_sources = {
        "rules-only": ["rules-only/gatekeeper.jsonl", "v0.4-wrong/rules-only/gatekeeper.jsonl"],
        "v0.3": ["v0.3/gatekeeper.jsonl", "v0.4-wrong/v0.3/gatekeeper.jsonl"],
        "v0.4": ["v0.4-regression/gatekeeper.jsonl", "v0.4-wrong/v0.4/gatekeeper.jsonl"],
    }
    for s, files in qg_sources.items():
        for f in files:
            for r in read(os.path.join(R, f)):
                if r["id"] in truth:
                    S[s][r["id"]].append({"verdict": qg_outcome(r), "message": qg_message(r),
                                          "latency_ms": (r.get("latency_ms") or {}).get("total"), "run": r["run"]})
    return S


def majority(runs):
    c = Counter(x["verdict"] for x in runs).most_common()
    if not c:
        return None
    return "tie" if len(c) > 1 and c[0][1] == c[1][1] else c[0][0]


def rep(runs, maj):
    return next((x for x in runs if x["verdict"] == maj), runs[0] if runs else None)


def pct(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def write_sheet(truth, S):
    lines = ["# Right-reason sheet: baselines on heldout3", "",
             "Strict: RIGHT only if the message names the actual bug in `fault`.", ""]
    for qid, t in sorted(truth.items()):
        if t["split"] != "heldout3" or not t["faulty"]:
            continue
        rows = []
        for s in ("SQLFluff (correctness)", "SQLFluff (all rules)", "sqlsure", "plain LLM"):
            runs = S[s].get(qid, [])
            m = majority(runs)
            if m in ("invalid", "warning"):
                x = rep(runs, m)
                rows.append(f"- **{s}** {m} {sum(r['verdict'] == m for r in runs)}/{len(runs)}: {x['message'][:400]}")
        if rows:
            lines += [f"## {qid} ({t['category']})", f"- SQL: `{t['sql']}`", f"- fault: {t['fault']}"] + rows + [""]
    with open(os.path.join(B, "right_reason_sheet.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote right_reason_sheet.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    truth = load_truth()
    S = load_systems(truth)
    if a.sheet:
        write_sheet(truth, S)
        return
    rr = json.load(open(os.path.join(B, "right_reason.json"), encoding="utf-8"))
    rr_qg = json.load(open(os.path.join(R, "v0.4-wrong", "right_reason.json"), encoding="utf-8"))

    def reason_ok(s, qid):
        src = rr_qg if s in ("rules-only", "v0.3", "v0.4") else rr
        j = src.get(s, {}).get(qid)
        if j is None:
            raise SystemExit(f"missing right-reason judgment: {s} / {qid}")
        return j["reason"] == "right"

    def result(s, qid):
        t, runs = truth[qid], S[s].get(qid, [])
        m = majority(runs)
        if m is None:
            return "n/a"
        if m in ("error", "tie"):
            return "crash"
        if t["faulty"]:
            if m == "valid":
                return "miss"
            if t["split"] == "heldout3" and s != "Spark EXPLAIN" and not reason_ok(s, qid):
                return "wrong_reason"
            return f"hit_{m}"
        return {"invalid": "false_alarm", "warning": "noise", "valid": "ok"}[m]

    out = ["## Baselines", "",
           "External baselines run on every frozen split, scored as pre-registered in `baselines/SCORING.md` "
           "(committed before any baseline run). Hits are faulty queries flagged invalid or warning; on heldout3 a "
           "hit must also name the actual bug (strict hand check, `results/baselines/right_reason.json`). False "
           "alarm = invalid on a correct query; noise = warning on a correct query. Plain LLM = gemini-2.5-flash "
           "with a short generic prompt (`baselines/plain_llm_prompt.txt`), 3 runs; v0.4 on the earlier splits is "
           "1 run (`results/v0.4-regression`).", ""]
    for split in SPLITS:
        qids = [q for q, t in truth.items() if t["split"] == split]
        nf = sum(truth[q]["faulty"] for q in qids)
        out += [f"### {split} ({len(qids)} queries: {nf} faulty, {len(qids) - nf} correct)"
                + (" (note only: used for v0.4 prompt tuning)" if split == "wrong_dev" else ""), "",
                "| system | hits (invalid + warning) | right-reason hits | misses | false alarms | noise | crash/tie | flips | median ms | runs |",
                "|---|---|---|---|---|---|---|---|---|---|"]
        for s in SYSTEMS:
            res = [result(s, q) for q in qids]
            if all(x == "n/a" for x in res):
                continue
            c = Counter(res)
            runs = [x for q in qids for x in S[s].get(q, [])]
            nruns = max((len(S[s].get(q, [])) for q in qids), default=0)
            flips = sum(len({x["verdict"] for x in S[s].get(q, [])}) > 1 for q in qids) if nruns > 1 else "-"
            hits = c["hit_invalid"] + c["hit_warning"] + c["wrong_reason"]
            rrh = f"{c['hit_invalid'] + c['hit_warning']}" if split == "heldout3" else "-"
            med = pct([x["latency_ms"] for x in runs], .5)
            wr = f", {c['wrong_reason']} wrong reason" if c["wrong_reason"] else ""
            med_s = "-" if med is None else (f"{med:.1f}" if med < 100 else f"{med:.0f}")
            out.append(f"| {s} | {hits} (inv {c['hit_invalid']}, warn {c['hit_warning']}{wr}) | "
                       f"{rrh} | {c['miss']} | {c['false_alarm']} | {c['noise']} | {c['crash']} | {flips} | "
                       f"{med_s} | {nruns} |")
        if split != "wrong_dev":
            cant = sum(1 for q in qids if (S["sqlsure"].get(q) or [{}])[0].get("state") == "cant_verify")
            cna = sum(1 for q in qids if (S["sqlsure"].get(q) or [{}])[0].get("state") == "could_not_analyse")
            out.append(f"\nsqlsure: {cant} \"can't verify\" (counted valid), {cna} \"could not analyse\" (parse failure, counted valid).")
        out.append("")
    # key heldout3 comparison
    key = sorted(q for q, t in truth.items() if t["split"] == "heldout3" and t["faulty"] and t["runs_fine"]
                 and result("rules-only", q) == "miss")
    out += ["### Key heldout3 comparison", "",
            f"The {len(key)} faulty heldout3 queries that Spark runs without error and that the rules miss: "
            "caught for the right reason by each system.", "",
            "| system | right-reason catches | wrong-reason flags |", "|---|---|---|"]
    for s in SYSTEMS:
        res = [result(s, q) for q in key]
        out.append(f"| {s} | {sum(x.startswith('hit') for x in res)}/{len(key)} | {res.count('wrong_reason')} |")
    out += ["", "| id | " + " | ".join(s for s in SYSTEMS if s not in ('Spark EXPLAIN', 'rules-only')) + " |",
            "|---|" + "---|" * (len(SYSTEMS) - 2)]
    for q in key:
        out.append(f"| {q} | " + " | ".join(result(s, q) for s in SYSTEMS if s not in ("Spark EXPLAIN", "rules-only")) + " |")
    # category breakdown heldout3
    cats = sorted({t["category"] for t in truth.values() if t["split"] == "heldout3"})
    sub = ["sqlsure", "plain LLM", "v0.4"]
    out += ["", "### heldout3 by category: sqlsure vs plain LLM vs v0.4", "",
            "Faulty: right-reason hits / n (wrong-reason flags in brackets). Controls: false alarms + noise.", "",
            "| category | faulty | controls | " + " | ".join(sub) + " |", "|---|---|---|" + "---|" * len(sub)]
    for c in cats:
        fq = [q for q, t in truth.items() if t["split"] == "heldout3" and t["category"] == c and t["faulty"]]
        cq = [q for q, t in truth.items() if t["split"] == "heldout3" and t["category"] == c and not t["faulty"]]
        cells = []
        for s in sub:
            h = sum(result(s, q).startswith("hit") for q in fq)
            w = sum(result(s, q) == "wrong_reason" for q in fq)
            fa = sum(result(s, q) in ("false_alarm", "noise") for q in cq)
            cells.append(f"{h}/{len(fq)}" + (f" [{w}]" if w else "") + (f", FA/noise {fa}" if fa else ""))
        out.append(f"| {c} | {len(fq)} | {len(cq)} | " + " | ".join(cells) + " |")
    # baseline beats v0.4
    good = lambda x: x.startswith("hit") or x == "ok"  # noqa: E731
    beats = []
    for split in ("dev", "heldout", "heldout2", "heldout3"):
        for q in sorted(q for q, t in truth.items() if t["split"] == split):
            v4 = result("v0.4", q)
            if good(v4):
                continue
            for s in ("Spark EXPLAIN", "SQLFluff (correctness)", "SQLFluff (all rules)", "sqlsure", "plain LLM"):
                b = result(s, q)
                if good(b):
                    beats.append(f"- {split} / {q}: {s} {b}, v0.4 {v4}")
    out += ["", "### Queries where a baseline beats v0.4", ""] + (beats or ["None."])
    # per-query messages for baselines on the key set (plain LLM + sqlsure)
    out += ["", "### Baseline messages on the key heldout3 set (representative run)", ""]
    for q in key:
        for s in ("sqlsure", "plain LLM"):
            runs = S[s].get(q, [])
            m = majority(runs)
            if m in ("invalid", "warning"):
                out.append(f"- {q} / {s} ({result(s, q)}): {rep(runs, m)['message'][:220]}")
    # runtime-only faults on heldout2: faulty with ANSI on but pass EXPLAIN
    ro = sorted(q for q, t in truth.items() if t["split"] == "heldout2" and t["faulty"] and t["explain_ok"])
    rr_ro = json.load(open(os.path.join(B, "runtime_only_right_reason.json"), encoding="utf-8"))
    out += ["", f"### Runtime-only faults (heldout2): {len(ro)} faulty queries that pass Spark EXPLAIN with ANSI on", "",
            "Right reason = the message names the actual runtime risk (hand check, "
            "`results/baselines/runtime_only_right_reason.json`). \"LLM needed\" = runs whose verdict required an LLM call.", "",
            "| system | flagged (majority) | right reason | flips | LLM needed |", "|---|---|---|---|---|"]
    for s in ("rules-only", "v0.3", "v0.4", "plain LLM"):
        flagged = [q for q in ro if majority(S[s].get(q, [])) in ("invalid", "warning")]
        right = [q for q in flagged if rr_ro.get(s, {}).get(q, {}).get("reason") == "right"]
        nr = max(len(S[s].get(q, [])) for q in ro)
        flips = sum(len({x["verdict"] for x in S[s].get(q, [])}) > 1 for q in ro) if nr > 1 else "-"
        need = {"rules-only": "never (no LLM)",
                "v0.3": "for 7 of 12 (the 6 warnings and the 1 miss); the 5 invalid verdicts come from rules without a call",
                "v0.4": "for 7 of 12 (the 6 warnings and the 1 miss); the 5 invalid verdicts come from rules without a call",
                "plain LLM": "always"}[s]
        out.append(f"| {s} | {len(flagged)}/{len(ro)} | {len(right)}/{len(ro)} | {flips} | {need} |")
    out += ["", "Per query (verdict of each run):", "", "| id | rules-only | v0.3 | v0.4 | plain LLM | plain LLM right reason |",
            "|---|---|---|---|---|---|"]
    for q in ro:
        cells = [" ".join(x["verdict"] for x in S[s].get(q, [])) for s in ("rules-only", "v0.3", "v0.4", "plain LLM")]
        pr = rr_ro["plain LLM"].get(q, {"reason": "-", "note": "not flagged"})
        out.append(f"| {q} | " + " | ".join(cells) + f" | {pr['reason']}: {pr['note']} |")
    calls = sum(r.get("api_calls", 0) for r in read(os.path.join(B, "plain_llm", "records.jsonl")))
    out += ["", f"Plain-LLM API calls: {calls}. SQLFluff, sqlsure and Spark EXPLAIN make no API calls.", ""]
    with open(os.path.join(B, "report_baselines.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(out))


if __name__ == "__main__":
    main()
