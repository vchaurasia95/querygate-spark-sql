"""Configuration resolution: kwargs > QUERYGATE_* env vars > defaults; auto mode
falls back to rules-only when no LLM is available."""
import pytest

from querygate_spark import validate
from querygate_spark.config import DEFAULT_MODEL, llm_available, resolve


def test_defaults():
    s = resolve(env={})
    assert s.model == DEFAULT_MODEL == "gemini/gemini-2.5-flash"
    assert s.mode == "auto" and s.api_key is None and s.api_base is None and s.timeout == 60.0


def test_env_vars():
    env = {"QUERYGATE_MODEL": "openai/gpt-4o-mini", "QUERYGATE_MODE": "LLM", "QUERYGATE_API_KEY": "k",
           "QUERYGATE_API_BASE": "http://h:1", "QUERYGATE_TIMEOUT": "12.5"}
    s = resolve(env=env)
    assert (s.model, s.mode, s.api_key, s.api_base, s.timeout) == ("openai/gpt-4o-mini", "llm", "k", "http://h:1", 12.5)


def test_kwargs_override_env():
    s = resolve(model="anthropic/claude", mode="rules", timeout=5, env={"QUERYGATE_MODEL": "x", "QUERYGATE_MODE": "llm"})
    assert (s.model, s.mode, s.timeout) == ("anthropic/claude", "rules", 5.0)


def test_bad_mode():
    with pytest.raises(ValueError):
        resolve(mode="fast", env={})


def test_llm_unavailable_without_litellm(no_litellm):
    ok, why = llm_available(resolve(env={}), env={})
    assert not ok and "litellm" in why


def test_gemini_accepts_google_api_key(fake_litellm):
    fake_litellm.keys_ok = False
    assert llm_available(resolve(env={}), env={"GOOGLE_API_KEY": "x"})[0]
    assert not llm_available(resolve(env={}), env={})[0]


def test_api_base_counts_as_available(fake_litellm):
    fake_litellm.keys_ok = False
    assert llm_available(resolve(model="ollama/llama3.1", api_base="http://localhost:11434", env={}), env={})[0]


def test_auto_falls_back_to_rules_with_notice(no_litellm):
    r = validate("SELECT id FROM users")
    assert r.mode == "rules" and r.verdict == "valid"
    assert r.notice and "rules-only" in r.notice.lower()


def test_llm_mode_without_llm_is_an_error(no_litellm):
    r = validate("SELECT id FROM users", mode="llm")
    assert r.verdict == "error" and r.exit_code == 3 and "litellm" in r.error
