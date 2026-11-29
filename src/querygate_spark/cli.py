"""`querygate` command line.

    querygate check query.sql [more.sql ...]
    querygate check -                # read SQL from stdin
    querygate check --mode rules --json query.sql
    querygate check --env-file ~/.querygate.env query.sql

Exit code (worst over all inputs): 0 valid, 1 warning, 2 invalid, 3 error.
"""
from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .core import validate
from .result import EXIT_CODES

_ICON = {"valid": "OK", "warning": "WARNING", "invalid": "INVALID", "error": "ERROR"}


def _read(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, encoding="utf-8") as f:
        return f.read()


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
    a = p.parse_args(argv)

    from .dotenv import load_dotenv_once
    try:
        load_dotenv_once(a.env_file) if a.env_file else load_dotenv_once()
    except FileNotFoundError as e:
        print(f"querygate: {e}", file=sys.stderr)
        return EXIT_CODES["error"]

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
            res = validate(sql, model=a.model, mode=a.mode, api_base=a.api_base, timeout=a.timeout)
        except ValueError as e:  # bad configuration
            print(f"querygate: {e}", file=sys.stderr)
            return EXIT_CODES["error"]
        worst = max(worst, res.exit_code) if res.verdict != "error" else EXIT_CODES["error"]
        if a.json:
            out.append({"file": path, **res.to_dict()})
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
    if a.json:
        print(json.dumps(out if len(out) != 1 else out[0], indent=2, default=str))
    return worst


if __name__ == "__main__":
    sys.exit(main())
