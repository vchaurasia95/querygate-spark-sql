"""`querygate` command line.

    querygate check query.sql [more.sql ...]
    querygate check -                # read SQL from stdin
    querygate check --mode rules --json query.sql
    querygate check --env-file ~/.querygate.env query.sql
    querygate check --suggest query.sql   # also ask the LLM for a suggested fix (extra call per LLM warning)
    querygate check -v query.sql     # trace of every stage on stderr; -vv adds the raw LLM response
    querygate check --schema schema.sql query.sql   # tables, columns, keys (default: QUERYGATE_SCHEMA or
                                                    # ./querygate-schema.{sql,json,yaml,yml} if present)

    querygate schema export --database sales   # write querygate-schema.sql from the Spark catalog

Exit code (worst over all inputs): 0 valid, 1 warning, 2 invalid, 3 error.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__, redact
from .core import validate
from .result import EXIT_CODES

RAW_LIMIT = 2000
TEXT_LIMIT = 500


def _cap(text: str, n: int = TEXT_LIMIT) -> str:
    return text if len(text) <= n else text[:n] + f"... [{len(text)} chars]"

_ICON = {"valid": "OK", "warning": "WARNING", "invalid": "INVALID", "error": "ERROR"}


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


def _schema_export(a) -> int:
    from .schema import export_schema
    try:
        text, names, missing = export_schema(tables=a.table, databases=a.database)
    except ImportError:
        print("querygate: schema export needs pyspark (or databricks-connect) installed", file=sys.stderr)
        return EXIT_CODES["error"]
    except Exception as e:
        print(f"querygate: schema export failed: {type(e).__name__}: {e}", file=sys.stderr)
        return EXIT_CODES["error"]
    if a.output == "-":
        sys.stdout.write(text)
    else:
        with open(a.output, "w", encoding="utf-8") as f:
            f.write(text)
    keyed = text.count("\n  PRIMARY KEY (")
    print(f"querygate: exported {len(names)} table(s), {keyed} with a key, to {a.output}", file=sys.stderr)
    for n in missing:
        print(f"querygate: could not read {n}", file=sys.stderr)
    return 0 if names else EXIT_CODES["error"]


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="querygate", description="Check Spark SQL before it runs.")
    p.add_argument("--version", action="version", version=f"querygate-spark {__version__}")
    sub = p.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check", help="check one or more SQL files ('-' for stdin)")
    c.add_argument("files", nargs="+")
    c.add_argument("--model", help="LiteLLM model string (env QUERYGATE_MODEL)")
    c.add_argument("--mode", choices=["auto", "rules", "llm"], help="env QUERYGATE_MODE (default auto)")
    c.add_argument("--api-base", help="base URL for self-hosted / Ollama (env QUERYGATE_API_BASE)")
    c.add_argument("--timeout", type=float, help="LLM timeout in seconds (env QUERYGATE_TIMEOUT)")
    c.add_argument("--env-file", help="load this .env file (env QUERYGATE_ENV_FILE; default ./.env if present)")
    c.add_argument("--json", action="store_true", help="machine-readable output")
    sg = c.add_mutually_exclusive_group()
    sg.add_argument("--schema", action="append", metavar="PATH",
                    help="schema file: CREATE TABLE DDL (.sql) or tables/keys (.json, .yaml); repeat to merge. "
                         "Enables the join fan-out, unknown column and unknown table checks "
                         "(env QUERYGATE_SCHEMA; default ./querygate-schema.* if present)")
    sg.add_argument("--no-schema", action="store_true", help="ignore any schema file or Spark catalog")
    g = c.add_mutually_exclusive_group()
    g.add_argument("--suggest", dest="suggest", action="store_const", const=True, default=None,
                   help="when the LLM raises a warning, make one more LLM call for a suggested fix "
                        "(unverified; env QUERYGATE_SUGGEST; default off)")
    g.add_argument("--no-suggestions", dest="suggest", action="store_const", const=False,
                   help="no suggested fixes, even if QUERYGATE_SUGGEST is set")
    c.add_argument("-v", "--verbose", action="count", default=0,
                   help="trace every stage on stderr (-vv also prints the raw LLM response)")
    sc = sub.add_parser("schema", help="schema file tools")
    ssub = sc.add_subparsers(dest="schema_command", required=True)
    ex = ssub.add_parser("export", help="write a schema file (CREATE TABLE with keys) from a Spark session")
    ex.add_argument("--table", action="append", default=[], metavar="NAME", help="table to export (repeatable)")
    ex.add_argument("--database", action="append", default=[], metavar="DB",
                    help="export every table in this database or catalog.schema (repeatable); "
                         "default: the current database when no --table is given")
    ex.add_argument("-o", "--output", default="querygate-schema.sql",
                    help="output file ('-' for stdout; default querygate-schema.sql)")
    a = p.parse_args(argv)
    if a.command == "schema":
        return _schema_export(a)

    from .dotenv import load_dotenv_once
    try:
        load_dotenv_once(a.env_file) if a.env_file else load_dotenv_once()
    except FileNotFoundError as e:
        print(f"querygate: {e}", file=sys.stderr)
        return EXIT_CODES["error"]

    if a.suggest and a.mode == "rules":
        print("querygate: --suggest needs the LLM; ignored with --mode rules", file=sys.stderr)
    worst, out = 0, []
    for path in a.files:
        try:
            sql = _read(path)
        except OSError as e:
            res_d = {"file": path, "verdict": "error", "error": str(e)}
            worst = max(worst, EXIT_CODES["error"])
            out.append(res_d)
            if not a.json:
                print(f"{path}: ERROR {e}", file=sys.stderr)
            continue
        try:
            res = validate(sql, model=a.model, mode=a.mode, api_base=a.api_base, timeout=a.timeout,
                           suggest=a.suggest, schema=False if a.no_schema else a.schema)
        except ValueError as e:  # bad configuration
            print(f"querygate: {e}", file=sys.stderr)
            return EXIT_CODES["error"]
        worst = max(worst, res.exit_code) if res.verdict != "error" else EXIT_CODES["error"]
        secrets = redact.collect()
        if a.verbose:
            name = "<stdin>" if path == "-" else path
            for line in format_trace(name, res.trace, a.verbose):
                print(redact.scrub(line, secrets), file=sys.stderr)
        if a.json:
            out.append(redact.scrub({"file": path, **res.to_dict()}, secrets))
            continue
        name = "<stdin>" if path == "-" else path
        print(f"{name}: {_ICON[res.verdict]}  (stage: {res.stage or '-'}, mode: {res.mode}"
              + (f", model: {res.model}" if res.llm_called else "") + ")")
        if res.notice:
            print(f"  note: {res.notice}")
        if res.error:
            print(f"  error: {res.error}")
        for m in res.messages:
            print(f"  - [{m.source}] {m.text}")
            if m.suggestion:
                print(f"    suggestion (unverified, check against your schema): {m.suggestion}")
    if a.json:
        print(json.dumps(out if len(out) != 1 else out[0], indent=2, default=str))
    return worst


def format_trace(name: str, trace: list, level: int = 1) -> list:
    """Human-readable lines for a Result.trace (no secret values are ever in it)."""
    out = [f"[querygate] {name}"]
    for r in trace:
        st = r.get("stage")
        if st == "config":
            status = r.get("env_file_status")
            env = {"loaded": f"{r.get('env_file')} (keys: {', '.join(r.get('env_keys_loaded') or []) or 'none new'})",
                   "disabled": "disabled (QUERYGATE_DOTENV)", "none": "none",
                   "not attempted": "not loaded"}.get(status, str(status))
            key = (f"found via {r['api_key_source']}" if r.get("api_key_found") else "not found")
            out += [f"  config: .env: {env}",
                    f"          mode: {r['mode_requested']} -> {r['mode_used']} ({r['mode_reason']})",
                    f"          model: {r['model']}; API key: {key}"
                    + (f"; api_base: {r['api_base']}" if r.get("api_base") else "")
                    + f"; timeout: {r.get('timeout_s')}s",
                    f"          suggested fixes: {r.get('suggest_reason', 'off')}"]
        elif st == "input":
            out.append(f"  input: {r['chars_before']} -> {r['chars_after']} chars"
                       + (" (whitespace / trailing ';' removed)" if r.get("normalized") else " (unchanged)"))
        elif st == "schema":
            if not r.get("source"):
                out.append(f"  schema: {r.get('note')}")
            else:
                out.append(f"  schema: from {r['source']}; tables found: {', '.join(r.get('found') or []) or 'none'}"
                           + (f"; not in schema: {', '.join(r['missing'])}" if r.get("missing") else ""))
        elif st == "parser":
            msg = f": {r['message']}" if r.get("message") else ""
            out.append(f"  parser: {r['result']}{msg} ({r['ms']:.2f} ms)")
        elif st == "rules":
            if r.get("skipped"):
                out.append(f"  rules: skipped ({r['skipped']})")
                continue
            fs = r.get("findings") or []
            out.append(f"  rules: {len(fs)} finding(s) ({r['ms']:.2f} ms)" if fs else
                       f"  rules: no findings ({r['ms']:.2f} ms)")
            for f in fs:
                out.append(f"    - [{f['severity']}] {f['rule']}: {f['message']}")
            if r.get("short_circuit"):
                out.append("    short-circuit: a certain finding decides the verdict; LLM not called")
        elif st == "llm":
            if r.get("skipped"):
                out.append(f"  llm: skipped ({r['skipped']})")
                continue
            line = f"  llm: called {r['prompt']} on {r['model']}"
            if "ms" in r:
                line += f" ({r['ms']:.0f} ms)"
            out.append(line)
            if r.get("error"):
                out.append(f"    error: {r['error']}")
                continue
            u = r.get("usage")
            if u:
                out.append(f"    tokens: prompt {u.get('prompt_tokens')}, completion {u.get('completion_tokens')},"
                           f" total {u.get('total_tokens')}")
            jp = r.get("json_parse")
            out.append(f"    response_format: {r.get('response_format')}; JSON: "
                       + {"json": "parsed directly", "fenced": "extracted from a ```json block (fallback)",
                          "embedded": "extracted from surrounding text (fallback)",
                          "failed": "could not be parsed"}.get(jp, str(jp)))
            out.append(f"    verdict: {r.get('verdict')}")
            if r.get("summary"):
                out.append(f"    summary: {_cap(r['summary'])}")
            if r.get("warning"):
                out.append(f"    warning: {_cap(r['warning'])}")
            if level >= 2 and r.get("raw") is not None:
                raw = r["raw"]
                cut = f"\n    ... [truncated, {len(raw)} chars total]" if len(raw) > RAW_LIMIT else ""
                out.append("    raw response:\n      " + raw[:RAW_LIMIT].replace("\n", "\n      ") + cut)
        elif st == "suggest":
            if r.get("skipped"):
                out.append(f"  suggest: skipped ({r['skipped']})")
                continue
            out.append(f"  suggest: called {r['prompt']} on {r['model']}" + (f" ({r['ms']:.0f} ms)" if "ms" in r else ""))
            if r.get("error"):
                out.append(f"    error: {r['error']}")
                continue
            out.append(f"    suggestion: {_cap(r['suggestion'])}" if r.get("suggestion")
                       else "    suggestion: none (the model was not confident of a safe fix)"
                       if r.get("json_parse") != "failed" else "    suggestion: none (response was not valid JSON)")
            if level >= 2 and r.get("raw") is not None:
                out.append("    raw response:\n      " + _cap(r["raw"], RAW_LIMIT).replace("\n", "\n      "))
        elif st == "merge":
            out.append(f"  merge: kept {', '.join(r.get('kept') or []) or 'nothing'}"
                       + (f"; dropped {', '.join(r['dropped'])}" if r.get("dropped") else ""))
        elif st == "final":
            out.append(f"  final: {r['verdict']} (exit code {r['exit_code']}; decided by {r.get('decided_by') or '-'})"
                       + (f"; note: {r['notice']}" if r.get("notice") else "")
                       + (f"; error: {r['error']}" if r.get("error") else ""))
    return out


if __name__ == "__main__":
    sys.exit(main())
