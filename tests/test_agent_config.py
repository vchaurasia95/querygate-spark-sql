"""The LLM is called with the benchmarked settings: temperature 0, top_p 0.9,
top_k 1 for Gemini, and JSON output requested."""
from querygate_spark import llm
from querygate_spark.config import resolve


def test_completion_settings_gemini(fake_litellm):
    llm.complete("system text", "SELECT 1", resolve(model="gemini/gemini-2.5-flash", api_key="k"))
    kw = fake_litellm.calls[0]
    assert kw["model"] == "gemini/gemini-2.5-flash"
    assert kw["temperature"] == 0.0 and kw["top_p"] == 0.9 and kw["top_k"] == 1
    assert kw["response_format"] == {"type": "json_object"}
    assert kw["drop_params"] is True
    assert kw["messages"][0] == {"role": "system", "content": "system text"}
    assert kw["messages"][1] == {"role": "user", "content": "SELECT 1"}
    assert kw["api_key"] == "k"


def test_no_top_k_for_other_providers(fake_litellm):
    llm.complete("s", "u", resolve(model="openai/gpt-4o-mini", api_key="k"))
    assert "top_k" not in fake_litellm.calls[0]


def test_api_base_passed(fake_litellm):
    llm.complete("s", "u", resolve(model="ollama/llama3.1", api_base="http://localhost:11434"))
    kw = fake_litellm.calls[0]
    assert kw["api_base"] == "http://localhost:11434" and "api_key" not in kw


def test_response_format_fallback(fake_litellm):
    fake_litellm.queue = [ValueError("response_format not supported"), '{"isValidSQL": true}']
    out = llm.complete("s", "u", resolve(model="openai/x", api_key="k"))
    assert out == '{"isValidSQL": true}'
    assert "response_format" in fake_litellm.calls[0] and "response_format" not in fake_litellm.calls[1]
