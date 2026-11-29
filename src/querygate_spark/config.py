"""Configuration: validate() kwargs and CLI flags override environment variables.

| env var             | meaning                                                         |
|---------------------|-----------------------------------------------------------------|
| QUERYGATE_MODEL     | LiteLLM model string (default gemini/gemini-2.5-flash)          |
| QUERYGATE_MODE      | auto | rules | llm (default auto)                               |
| QUERYGATE_API_KEY   | API key passed to LiteLLM as api_key (overrides provider vars)  |
| QUERYGATE_API_BASE  | base URL for self-hosted / Ollama endpoints                     |
| QUERYGATE_TIMEOUT   | LLM request timeout in seconds (default 60)                     |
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


def resolve(model=None, mode=None, api_key=None, api_base=None, timeout=None, env=None) -> Settings:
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
