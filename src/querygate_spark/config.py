"""Configuration: validate() kwargs and CLI flags override environment variables.

| env var             | meaning                                                         |
|---------------------|-----------------------------------------------------------------|
| QUERYGATE_MODEL     | LiteLLM model string (default gemini/gemini-2.5-flash)          |
| QUERYGATE_MODE      | auto | rules | llm (default auto)                               |
| QUERYGATE_API_KEY   | API key passed to LiteLLM as api_key (overrides provider vars)  |
| QUERYGATE_API_BASE  | base URL for self-hosted / Ollama endpoints                     |
| QUERYGATE_TIMEOUT   | LLM request timeout in seconds (default 60)                     |
| QUERYGATE_SUGGEST   | 1 / true / yes: ask the LLM for a suggested fix (default off)   |
| QUERYGATE_ENV_FILE  | explicit .env file to load (default: ./.env if present)         |
| QUERYGATE_DOTENV    | set to 0 / false / no to disable .env loading                   |

A .env file fills in only variables that are not already set in the real
environment; kwargs and CLI flags override both (see dotenv.py).

Provider keys are read by LiteLLM from its standard variables (GEMINI_API_KEY or
GOOGLE_API_KEY, OPENAI_API_KEY, ANTHROPIC_API_KEY, ...).
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Optional

DEFAULT_MODEL = "gemini/gemini-2.5-flash"
MODES = ("auto", "rules", "llm")


@dataclass
class Settings:
    model: str = DEFAULT_MODEL
    mode: str = "auto"
    api_key: Optional[str] = None
    api_base: Optional[str] = None
    timeout: float = 60.0
    suggest: bool = False   # second LLM call for a suggested fix, only on LLM warnings


def _flag(v) -> bool:
    return v.strip().lower() in ("1", "true", "yes", "on") if isinstance(v, str) else bool(v)


def resolve(model=None, mode=None, api_key=None, api_base=None, timeout=None, env=None, suggest=None) -> Settings:
    if env is None:
        # lazily load ./.env (or QUERYGATE_ENV_FILE) once; real env vars win
        from .dotenv import load_dotenv_once
        load_dotenv_once()
        env = os.environ
    mode = (mode or env.get("QUERYGATE_MODE") or "auto").strip().lower()
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}, got {mode!r}")
    t = timeout if timeout is not None else env.get("QUERYGATE_TIMEOUT")
    return Settings(
        model=model or env.get("QUERYGATE_MODEL") or DEFAULT_MODEL,
        mode=mode,
        api_key=api_key or env.get("QUERYGATE_API_KEY") or None,
        api_base=api_base or env.get("QUERYGATE_API_BASE") or None,
        timeout=float(t) if t not in (None, "") else 60.0,
        suggest=_flag(suggest) if suggest is not None else _flag(env.get("QUERYGATE_SUGGEST") or ""),
    )


def _gemini_key_alias(env) -> Optional[str]:
    """LiteLLM's Gemini provider reads GEMINI_API_KEY; accept GOOGLE_API_KEY too."""
    return env.get("GEMINI_API_KEY") or env.get("GOOGLE_API_KEY")


def llm_available(s: Settings, env=None) -> tuple[bool, str]:
    """Can LLM mode run? Returns (ok, reason-if-not)."""
    env = os.environ if env is None else env
    try:
        import litellm  # noqa: F401
    except ImportError:
        return False, "litellm is not installed (pip install 'querygate-spark[llm]')"
    if s.api_key or s.api_base:
        return True, ""
    if s.model.startswith(("gemini/", "gemini-")) and _gemini_key_alias(env):
        return True, ""
    try:
        import litellm
        info = litellm.validate_environment(model=s.model)
        if info.get("keys_in_environment"):
            return True, ""
        missing = ", ".join(info.get("missing_keys") or []) or "a provider API key"
        return False, f"no API key found for model {s.model!r} (set {missing}, or QUERYGATE_API_KEY)"
    except Exception as e:  # unknown provider string etc.
        return False, f"cannot use model {s.model!r}: {e}"


_PROVIDER_KEYS = {"openai/": "OPENAI_API_KEY", "anthropic/": "ANTHROPIC_API_KEY", "azure/": "AZURE_API_KEY",
                  "mistral/": "MISTRAL_API_KEY", "groq/": "GROQ_API_KEY", "cohere/": "COHERE_API_KEY",
                  "deepseek/": "DEEPSEEK_API_KEY", "together_ai/": "TOGETHERAI_API_KEY",
                  "openrouter/": "OPENROUTER_API_KEY"}


def key_source(s: Settings, env=None, explicit_api_key: Optional[str] = None) -> Optional[str]:
    """NAME of where the API key comes from (never the value), or None if no key.
    Adds ' (from .env)' when the variable was loaded from a .env file."""
    env = os.environ if env is None else env
    from .dotenv import last_load

    def tag(name):
        return f"{name} (from .env)" if name in (last_load.get("keys") or []) else name
    if explicit_api_key:
        return "api_key argument"
    if s.api_key:
        return tag("QUERYGATE_API_KEY")
    if s.model.startswith(("gemini/", "gemini-")):
        for name in ("GEMINI_API_KEY", "GOOGLE_API_KEY"):
            if env.get(name):
                return tag(name)
        return None
    for prefix, name in _PROVIDER_KEYS.items():
        if s.model.startswith(prefix) and env.get(name):
            return tag(name)
    return None


def safe_url(url: Optional[str]) -> Optional[str]:
    """scheme://host[:port] only (drops credentials, path and query)."""
    if not url:
        return None
    from urllib.parse import urlsplit
    u = urlsplit(url)
    host = u.hostname or ""
    if u.port:
        host += f":{u.port}"
    return f"{u.scheme}://{host}" if u.scheme else host or None
