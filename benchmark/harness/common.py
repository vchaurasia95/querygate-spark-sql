"""Shared helpers for the benchmark harness: query loading and paths."""
import glob
import json
import os
import platform
import re
import sys

HARNESS = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HARNESS)
REPO = os.path.dirname(BENCH)
QUERIES = os.path.join(BENCH, "queries")
RESULTS = os.path.join(BENCH, "results")

_HDR = re.compile(r"^--\s*([a-z_]+):\s?(.*)$")


def load_queries(split="all"):
    """Return a list of dicts (header fields + 'sql' + 'path'), sorted by split then id."""
    out = []
    for path in glob.glob(os.path.join(QUERIES, "**", "*.sql"), recursive=True):
        if os.sep + "wrong_answer" + os.sep in path:
            continue  # wrong-answer splits have their own loader (wrong_answer_truth.py)
        meta, body = {}, []
        with open(path, encoding="utf-8") as f:
            for line in f:
                m = _HDR.match(line.rstrip("\n"))
                if m and not body:
                    meta[m.group(1)] = m.group(2).strip()
                elif line.strip():
                    body.append(line.rstrip("\n"))
        meta["sql"] = " ".join(body).strip().rstrip(";")
        meta["path"] = os.path.relpath(path, BENCH).replace("\\", "/")
        out.append(meta)
    if split == "dev60":  # v0.3 development set: pilot dev + v0.2 held-out
        out = [q for q in out if q.get("split") in ("dev", "heldout")]
    elif split != "all":
        out = [q for q in out if q.get("split") == split]
    order = {"dev": 0, "heldout": 1, "heldout2": 2}
    return sorted(out, key=lambda q: (order.get(q.get("split"), 9), q["id"]))


def fault_tokens(q):
    return [t.strip().lower() for t in q.get("fault_token", "").split("|") if t.strip()]


def load_env_file():
    """Load GOOGLE_API_KEY etc. from the repo .env without printing anything."""
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(REPO, ".env"))
    except ImportError:
        pass


def write_jsonl(path, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, default=str) + "\n")


def read_jsonl(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def pkg_version(name):
    try:
        from importlib.metadata import version
        return version(name)
    except Exception:
        return None


def environment(extra=None):
    env = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "packages": {p: pkg_version(p) for p in (
            "pyspark", "sqlglot", "google-adk", "google-genai", "python-dotenv")},
    }
    env.update(extra or {})
    return env
