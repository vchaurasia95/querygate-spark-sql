"""Minimal built-in .env support (no extra dependency).

Format: KEY=VALUE per line; optional leading `export `; values may be single-
quoted (literal) or double-quoted (\\n, \\t, \\", \\\\ escapes); `#` starts a
comment on its own line or after an unquoted value (preceded by whitespace);
blank lines are ignored. Malformed lines are skipped (logged once at debug).

Loading rules (see load_dotenv_once):
- file: QUERYGATE_ENV_FILE or an explicit path (must exist), else ./.env in the
  current working directory only (no search of parent directories; silent if absent)
- only variables NOT already in the environment are set (real env wins)
- opt-out: QUERYGATE_DOTENV=0 / false / no / off
- values are never logged; at debug level only the loaded key names are
"""
from __future__ import annotations

import logging
import os
import re
from typing import Optional

log = logging.getLogger("querygate_spark.dotenv")

_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]*$")
_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\"}
_loaded = False
# status of the last load attempt, for verbose output (key NAMES only, never values)
last_load = {"status": "not attempted", "path": None, "keys": []}


def parse(text: str) -> dict:
    """Parse .env text into a dict. Later duplicates override earlier ones."""
    out, bad = {}, 0
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export ") or line.startswith("export\t"):
            line = line[7:].lstrip()
        if "=" not in line:
            bad += 1
            continue
        key, _, rest = line.partition("=")
        key = key.strip()
        if not _KEY.match(key):
            bad += 1
            continue
        rest = rest.lstrip()
        value = _parse_value(rest)
        if value is None:
            bad += 1
            continue
        out[key] = value
    if bad:
        log.debug("skipped %d malformed .env line(s)", bad)
    return out


def _parse_value(rest: str) -> Optional[str]:
    if not rest:
        return ""
    q = rest[0]
    if q in ("'", '"'):
        buf, i = [], 1
        while i < len(rest):
            c = rest[i]
            if q == '"' and c == "\\" and i + 1 < len(rest):
                buf.append(_ESCAPES.get(rest[i + 1], "\\" + rest[i + 1]))
                i += 2
                continue
            if c == q:
                tail = rest[i + 1:].strip()
                if tail and not tail.startswith("#"):
                    return None  # garbage after the closing quote
                return "".join(buf)
            buf.append(c)
            i += 1
        return None  # unterminated quote
    # unquoted: strip an inline comment (" #...") and surrounding whitespace
    m = re.search(r"\s#", rest)
    if m:
        rest = rest[:m.start()]
    return rest.strip()


def _disabled(env) -> bool:
    return str(env.get("QUERYGATE_DOTENV", "1")).strip().lower() in ("0", "false", "no", "off")


def load_dotenv_once(path: Optional[str] = None, env=None, force: bool = False) -> list:
    """Load a .env file into `env` (default os.environ) once per process.

    path: explicit file (missing -> FileNotFoundError). If None, use
    QUERYGATE_ENV_FILE (also must exist) or ./.env (silently skipped if absent).
    Returns the list of keys that were set.
    """
    global _loaded
    env = os.environ if env is None else env
    if _loaded and not force and path is None:
        return []
    _loaded = True
    if _disabled(env):
        last_load.update(status="disabled", path=None, keys=[])
        return []
    explicit = path or env.get("QUERYGATE_ENV_FILE") or None
    target = explicit or os.path.join(os.getcwd(), ".env")
    if not os.path.isfile(target):
        last_load.update(status="none", path=None, keys=[])
        if explicit:
            last_load.update(status="missing", path=explicit)
            raise FileNotFoundError(f".env file not found: {explicit}")
        return []
    with open(target, encoding="utf-8-sig") as f:
        values = parse(f.read())
    set_keys = []
    for k, v in values.items():
        if k not in env:
            env[k] = v
            set_keys.append(k)
    last_load.update(status="loaded", path=os.path.abspath(target), keys=sorted(set_keys))
    from .redact import is_secret_name
    _secret_values.update(v for k, v in values.items() if v and is_secret_name(k))
    if set_keys:
        log.debug("loaded %s from %s", ", ".join(sorted(set_keys)), target)
    return set_keys


# values of secret-looking variables read from a .env file, for redaction
_secret_values: set = set()


def loaded_secret_values() -> set:
    return set(_secret_values)


def _reset_for_tests():
    global _loaded
    _loaded = False
    last_load.update(status="not attempted", path=None, keys=[])
    _secret_values.clear()
