"""LLM calls through LiteLLM, plus robust JSON extraction from model output."""
from __future__ import annotations

import json
import os
import re
from typing import Optional

from .config import Settings, _gemini_key_alias

_FENCED = re.compile(r"`{3}(?:json)?\s*(\{.*?\})\s*`{3}", re.S)


def extract_json(text: Optional[str]) -> Optional[dict]:
    """Parse a JSON object from model output (see extract_json_info)."""
    return extract_json_info(text)[0]


def extract_json_info(text: Optional[str]):
    """Parse a JSON object from model output: plain JSON, a ```json fenced block,
    or the first balanced {...} object embedded in prose. None if nothing parses."""
    """Return (obj, how): how is "json", "fenced" or "embedded", or (None, None)."""
    if not text:
        return None, None
    s = text.strip()
    try:
        obj = json.loads(s)
        return (obj, "json") if isinstance(obj, dict) else (None, None)
    except ValueError:
        pass
    m = _FENCED.search(s)
    if m:
        try:
            obj = json.loads(m.group(1))
            if isinstance(obj, dict):
                return obj, "fenced"
        except ValueError:
            pass
    # first balanced {...} (string-aware)
    start = s.find("{")
    while start != -1:
        depth, in_str, esc = 0, False, False
        for i in range(start, len(s)):
            c = s[i]
            if in_str:
                if esc:
                    esc = False
                elif c == "\\":
                    esc = True
                elif c == '"':
                    in_str = False
            elif c == '"':
                in_str = True
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    try:
                        obj = json.loads(s[start:i + 1])
                        if isinstance(obj, dict):
                            return obj, "embedded"
                    except ValueError:
                        pass
                    break
        start = s.find("{", start + 1)
    return None, None


def complete(system: str, user: str, s: Settings) -> str:
    """One chat completion; returns the response text (see complete_ex)."""
    return complete_ex(system, user, s)["text"]


def complete_ex(system: str, user: str, s: Settings) -> dict:
    """One chat completion: temperature 0 and JSON output where supported.
    Returns {"text", "usage", "response_format"}. Raises on transport/auth errors."""
    import litellm
    kwargs = dict(model=s.model, temperature=0.0, top_p=0.9, timeout=s.timeout, drop_params=True,
                  messages=[{"role": "system", "content": system}, {"role": "user", "content": user}])
    if s.model.startswith(("gemini/", "vertex_ai/")):
        kwargs["top_k"] = 1  # matches the benchmarked configuration
    key = s.api_key or (_gemini_key_alias(os.environ) if s.model.startswith("gemini/") else None)
    if key:
        kwargs["api_key"] = key
    if s.api_base:
        kwargs["api_base"] = s.api_base
    rf = "json_object"
    try:
        resp = litellm.completion(response_format={"type": "json_object"}, **kwargs)
    except Exception as e:
        # some providers/models reject response_format entirely: retry as plain text
        if "response_format" in str(e) or "json" in str(e).lower():
            resp = litellm.completion(**kwargs)
            rf = "none (provider rejected response_format)"
        else:
            raise
    usage = None
    u = getattr(resp, "usage", None)
    if u is not None:
        usage = {k: getattr(u, k, None) for k in ("prompt_tokens", "completion_tokens", "total_tokens")}
        if not any(v is not None for v in usage.values()):
            usage = None
    return {"text": resp.choices[0].message.content or "", "usage": usage, "response_format": rf}
