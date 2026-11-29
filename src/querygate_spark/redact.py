"""Redaction safeguard: scrub known secret values from any text QueryGate
outputs (verbose trace, raw LLM response, JSON output).

Secrets = the api_key in use, values of environment variables whose NAME looks
secret (KEY, TOKEN, SECRET, PASSWORD, CREDENTIAL, AUTH), and the same for values
read from a .env file. Values shorter than 6 characters are ignored to avoid
scrubbing ordinary words.
"""
from __future__ import annotations

import os
import re
from typing import Iterable, Optional

_SECRET_NAME = re.compile(r"(KEY|TOKEN|SECRET|PASSWORD|PASSWD|CREDENTIAL|AUTH)", re.I)
MASK = "[REDACTED]"
MIN_LEN = 6


def is_secret_name(name: str) -> bool:
    return bool(_SECRET_NAME.search(name or ""))


def collect(api_key: Optional[str] = None, env=None) -> list:
    env = os.environ if env is None else env
    vals = set()
    if api_key:
        vals.add(api_key)
    for k, v in env.items():
        if v and is_secret_name(k):
            vals.add(v)
    from .dotenv import loaded_secret_values
    vals |= loaded_secret_values()
    return sorted((v for v in vals if len(v) >= MIN_LEN), key=len, reverse=True)


def scrub(text, secrets: Iterable[str]):
    """Replace every occurrence of each secret with [REDACTED]. Works on str,
    and recursively on lists/dicts (other types are returned unchanged)."""
    if isinstance(text, str):
        for s in secrets:
            if s and s in text:
                text = text.replace(s, MASK)
        return text
    if isinstance(text, list):
        return [scrub(x, secrets) for x in text]
    if isinstance(text, dict):
        return {k: scrub(v, secrets) for k, v in text.items()}
    return text
