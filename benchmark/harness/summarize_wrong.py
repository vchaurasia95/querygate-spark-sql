"""Score the wrong-answer split (heldout3) for rules-only, v0.3 and v0.4.

  python summarize_wrong.py --sheet   writes v0.4-wrong/right_reason_sheet.md: every
                                      majority flag on a faulty query, with its message
                                      and the query's `fault`, for a strict hand check
  python summarize_wrong.py           scores, using v0.4-wrong/right_reason.json
                                      ({system: {id: {"reason": "right"|"wrong", "note": ...}}})

Per run: invalid (isValidSQL=false), warning (valid + warning), valid, error.
Majority over runs (3-way tie = "tie"). A faulty query counts as a HIT only if
its majority verdict is invalid or warning AND the hand check says the message
names the actual bug; otherwise "flagged, wrong reason". On correct controls,
invalid = false alarm and warning = noise.
"""
import argparse
import json
import os
import statistics
import sys
from collections import Counter, defaultdict

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402

R = os.path.join(common.RESULTS, "v0.4-wrong")
SYSTEMS = ["rules-only", "v0.3", "v0.4"]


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
    return "tie" if len(c) > 1 and c[0][1] == c[1][1] else c[0][0]


def message(r):
    if outcome(r) == "warning":
        return " || ".join(r.get("warnings") or [])
    return r.get("summary") or ""


def pct(xs, p):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def load():
    truth = {r["id"]: r for r in common.read_jsonl(os.path.join(common.RESULTS, "wrong-answer-truth", "truth.jsonl"))
             if r["split"] == "heldout3"}
    runs = {}
    for s in SYSTEMS:
        by = defaultdict(list)
        for r in common.read_jsonl(os.path.join(R, s, "gatekeeper.jsonl")):
            by[r["id"]].append(r)
        for v in by.values():
            v.sort(key=lambda r: r["run"])
        runs[s] = by
    return truth, runs


def per_query(truth, runs):
    rows = {}
    for s in SYSTEMS:
        for qid, t in truth.items():
            rs = runs[s].get(qid, [])
            outs = [outcome(r) for r in rs]
            maj = majority(outs)
            rep = next((r for r in rs if outcome(r) == maj), rs[0] if rs else None)
            rows[(s, qid)] = {
                "outs": outs, "maj": maj, "flip": len(set(outs)) > 1,
                "stable": f"{outs.count(maj)}/{len(outs)}" if maj not in (None, "tie") else "tie",
                "message": message(rep) if rep else "",
                "rule_findings": [f["rule"] for f in (rep or {}).get("rule_findings", [])],
                "llm_called": any(r.get("llm_called") for r in rs),
            }
    return rows


def write_sheet(truth, rows):
    lines = ["# Right-reason check sheet (heldout3)", "",
             "Strict: a flag is RIGHT only if its message names the actual bug in `fault`.", ""]
    for qid, t in sorted(truth.items()):
        if t["label"] != "faulty":
            continue
        flagged = [s for s in SYSTEMS if rows[(s, qid)]["maj"] in ("invalid", "warning")]
        if not flagged:
            continue
        lines += [f"## {qid} ({t['category']})", f"- SQL: `{t['sql']}`", f"- fault: {t['fault']}"]
        for s in flagged:
            x = rows[(s, qid)]
            lines.append(f"- **{s}** {x['maj']} {x['stable']} rules={x['rule_findings']}: {x['message']}")
        lines.append("")
    with open(os.path.join(R, "right_reason_sheet.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines))
    print("wrote right_reason_sheet.md")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sheet", action="store_true")
    a = ap.parse_args()
    truth, runs = load()
    rows = per_query(truth, runs)
    if a.sheet:
        write_sheet(truth, rows)
        return
    rr = json.load(open(os.path.join(R, "right_reason.json"), encoding="utf-8"))

    def result(s, qid):
        t, x = truth[qid], rows[(s, qid)]
        if x["maj"] in ("error", "tie", None):
            return "crash"
        if t["label"] == "faulty":
            if x["maj"] == "valid":
                return "miss"
            reason = rr.get(s, {}).get(qid, {}).get("reason")
            if reason is None:
                raise SystemExit(f"no right-reason judgment for {s}/{qid}")
            return f"hit_{x['maj']}" if reason == "right" else "flagged_wrong_reason"
        return {"invalid": "false_alarm", "warning": "noise", "valid": "correct_pass"}[x["maj"]]

    res = {(s, q): result(s, q) for s in SYSTEMS for q in truth}
    out = ["## v0.4: wrong-answer benchmark (heldout3)", "",
           "60 queries (36 faulty, 24 correct controls) that Spark accepts but that may return the wrong answer "
           "for what the SQL itself claims (aliases, names, structure). The input to QueryGate is the SQL alone. "
           "Truth comes from comparing each query with a reference query on Spark 4.0.1 "
           "(`harness/wrong_answer_truth.py`). All 60 pass Spark's EXPLAIN; 4 faulty ones fail at runtime with ANSI "
           "on. Majority of 3 runs (rules-only: 1 run, deterministic). A hit must name the actual bug "
           "(strict hand check in `v0.4-wrong/right_reason.json`); otherwise it is \"flagged, wrong reason\".", "",
           "| system | hits (invalid) | hits (warning) | flagged, wrong reason | misses | false alarms | noise | crash/tie | flips | median ms | p95 ms | API calls |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in SYSTEMS:
        c = Counter(res[(s, q)] for q in truth)
        recs = [r for q in truth for r in runs[s].get(q, [])]
        lat = [r["latency_ms"]["total"] for r in recs if r.get("latency_ms", {}).get("total") is not None]
        flips = sum(rows[(s, q)]["flip"] for q in truth)
        out.append(f"| {s} | {c['hit_invalid']} | {c['hit_warning']} | {c['flagged_wrong_reason']} | {c['miss']} | "
                   f"{c['false_alarm']} | {c['noise']} | {c['crash']} | {flips} | "
                   f"{pct(lat, .5):.0f} | {pct(lat, .95):.0f} | {sum(r.get('api_calls', 0) for r in recs)} |")
    # key table
    runs_fine = {q for q, t in truth.items() if t["label"] == "faulty" and t["ansi_on"]["outcome"] != "query_error"}
    key = [q for q in sorted(runs_fine) if res[("rules-only", q)] == "miss"]
    out += ["", "### Key table: faulty, Spark runs it without error (ANSI on), rules-only misses it", "",
            f"{len(key)} such queries. Did the LLM catch them for the right reason?", "",
            "| id | category | v0.3 | v0.4 | v0.4 message (representative run) |", "|---|---|---|---|---|"]
    for q in key:
        m = rows[("v0.4", q)]["message"].replace("|", "/")
        out.append(f"| {q} | {truth[q]['category']} | {res[('v0.3', q)]} {rows[('v0.3', q)]['stable']} | "
                   f"{res[('v0.4', q)]} {rows[('v0.4', q)]['stable']} | {m[:220]} |")
    for s in ("v0.3", "v0.4"):
        n = sum(res[(s, q)].startswith("hit") for q in key)
        out.append(f"\n{s}: {n}/{len(key)} caught for the right reason; "
                   f"{sum(res[(s, q)] == 'flagged_wrong_reason' for q in key)} flagged for a wrong reason.")
    # by category
    cats = sorted({t["category"] for t in truth.values()})
    out += ["", "### By category (faulty: hits / n, wrong-reason flags in brackets; controls: false alarms + noise)", "",
            "| category | faulty n | controls n | " + " | ".join(SYSTEMS) + " |", "|---|---|---|" + "---|" * len(SYSTEMS)]
    for c in cats:
        fq = [q for q, t in truth.items() if t["category"] == c and t["label"] == "faulty"]
        cq = [q for q, t in truth.items() if t["category"] == c and t["label"] == "correct"]
        cells = []
        for s in SYSTEMS:
            h = sum(res[(s, q)].startswith("hit") for q in fq)
            w = sum(res[(s, q)] == "flagged_wrong_reason" for q in fq)
            fa = sum(res[(s, q)] in ("false_alarm", "noise") for q in cq)
            cells.append(f"{h}/{len(fq)}" + (f" [{w}]" if w else "") + (f", FA/noise {fa}" if fa else ""))
        out.append(f"| {c} | {len(fq)} | {len(cq)} | " + " | ".join(cells) + " |")
    # listings
    for s in SYSTEMS:
        out += ["", f"### {s}: misses, wrong-reason flags, false alarms and noise", ""]
        for kind in ("miss", "flagged_wrong_reason", "false_alarm", "noise", "crash"):
            ids = [q for q in sorted(truth) if res[(s, q)] == kind]
            if not ids:
                continue
            out.append(f"- **{kind}** ({len(ids)}):")
            for q in ids:
                note = rr.get(s, {}).get(q, {}).get("note", "")
                msg = rows[(s, q)]["message"][:160] if kind != "miss" else ""
                out.append(f"  - {q}" + (f": {msg}" if msg else "") + (f" (note: {note})" if note else ""))
    with open(os.path.join(R, "report_v0.4.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(out))
    json.dump({f"{s}/{q}": res[(s, q)] for s in SYSTEMS for q in truth},
              open(os.path.join(R, "scores.json"), "w", encoding="utf-8"), indent=1)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print("\n".join(out))


if __name__ == "__main__":
    main()
