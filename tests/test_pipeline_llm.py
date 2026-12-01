"""LLM pipeline with a mocked LiteLLM: verdict mapping, warning merging, the
error-interpreter path, JSON fallback and failure handling."""
import json

from querygate_spark import validate
from querygate_spark.llm import extract_json

KW = dict(mode="llm", model="gemini/gemini-2.5-flash", api_key="k")


def test_valid(fake_litellm):
    fake_litellm.queue = ['{"isValidSQL": true, "summary": "Query is syntactically valid Spark SQL."}']
    r = validate("SELECT id FROM users", **KW)
    assert r.verdict == "valid" and r.stage == "model_validator" and r.llm_called and r.messages == []
    system = fake_litellm.calls[0]["messages"][0]["content"]
    assert "SELECT id FROM users" in system and 'Your internal name is "ModelBasedValidatorAgent"' in system


def test_llm_invalid(fake_litellm):
    fake_litellm.queue = ['{"isValidSQL": false, "summary": "Window function in WHERE."}']
    r = validate("SELECT x FROM t", **KW)
    assert r.verdict == "invalid" and r.messages[0].source == "llm"


def test_llm_warning_and_rule_warning_merge(fake_litellm):
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "Fan-out double counts amounts."})]
    r = validate("SELECT SUM(o.amount) FROM orders o JOIN items i ON i.oid = o.id WHERE total / divisor > 1", **KW)
    assert r.verdict == "warning"
    assert [m.source for m in r.messages] == ["rules", "llm"]


def test_llm_warning_repeating_rule_is_dropped(fake_litellm):
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "Division by divisor may be zero."})]
    r = validate("SELECT total / divisor FROM payments", **KW)
    assert r.verdict == "warning" and [m.source for m in r.messages] == ["rules"]


def test_error_interpreter_path(fake_litellm):
    fake_litellm.queue = ['{"isValidSQL": false, "summary": "The WHERE clause has no condition."}']
    r = validate("SELECT name FROM users WHERE", **KW)
    assert r.verdict == "invalid" and r.stage == "error_interpreter" and r.messages[0].source == "llm"
    system = fake_litellm.calls[0]["messages"][0]["content"]
    assert "Syntax error" in system and "ErrorInterpreterAgent" in system


def test_fenced_json_response(fake_litellm):
    fake_litellm.queue = ['Here you go:\n```json\n{"isValidSQL": true, "summary": "fine"}\n```']
    assert validate("SELECT id FROM users", **KW).verdict == "valid"


def test_non_json_in_llm_mode_is_error(fake_litellm):
    fake_litellm.queue = ["I think the query is fine."]
    r = validate("SELECT id FROM users", **KW)
    assert r.verdict == "error" and r.raw == "I think the query is fine."


def test_llm_exception_auto_falls_back(fake_litellm):
    fake_litellm.queue = [ConnectionError("network down")]
    r = validate("SELECT total / divisor FROM payments", mode="auto", model="gemini/gemini-2.5-flash", api_key="k")
    assert r.verdict == "warning" and r.stage == "rules" and "LLM call failed" in r.notice


def test_llm_exception_llm_mode_is_error(fake_litellm):
    fake_litellm.queue = [ConnectionError("network down")]
    r = validate("SELECT id FROM users", **KW)
    assert r.verdict == "error" and "network down" in r.error


def test_input_normalized_before_llm(fake_litellm):
    validate("  SELECT id FROM users;\n\n", **KW)
    assert fake_litellm.calls[0]["messages"][1]["content"] == "SELECT id FROM users"
    assert "SELECT id FROM users;" not in fake_litellm.calls[0]["messages"][0]["content"]


def test_extract_json_variants():
    assert extract_json('{"a": 1}') == {"a": 1}
    assert extract_json('```json\n{"a": 2}\n```') == {"a": 2}
    assert extract_json('Verdict: {"a": {"b": "}"}} trailing') == {"a": {"b": "}"}}
    assert extract_json("no json here") is None
    assert extract_json("") is None and extract_json("[1, 2]") is None


FANOUT_SQL = "SELECT SUM(o.amount) FROM orders o JOIN items i ON i.oid = o.id"
WARN = json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                   "warning_message": "SUM(o.amount) after the join counts each order per item.",
                   "suggestion": "Use SUM(DISTINCT o.amount)."})   # from the detection call: always ignored
FIX = json.dumps({"suggestion": "If amount is per order, sum o.amount from orders without the join."})


def test_suggestions_off_by_default_one_call(fake_litellm):
    fake_litellm.queue = [WARN]
    r = validate(FANOUT_SQL, **KW)
    m = r.messages[-1]
    assert r.verdict == "warning" and m.source == "llm" and m.suggestion is None
    assert len(fake_litellm.calls) == 1                      # no second call
    assert not any(t["stage"] == "suggest" for t in r.trace)


def test_detection_call_suggestion_is_ignored(fake_litellm):
    fake_litellm.queue = [WARN, json.dumps({"suggestion": None})]
    r = validate(FANOUT_SQL, suggest=True, **KW)
    assert r.messages[-1].suggestion is None                 # SUM(DISTINCT ...) from the detector never shows


def test_suggest_makes_second_call_with_sql_and_warning(fake_litellm):
    fake_litellm.queue = [WARN, FIX]
    r = validate(FANOUT_SQL, suggest=True, **KW)
    m = r.messages[-1]
    assert r.verdict == "warning" and m.suggestion == "If amount is per order, sum o.amount from orders without the join."
    assert r.to_dict()["messages"][-1]["suggestion"] == m.suggestion
    assert len(fake_litellm.calls) == 2
    system, user = (x["content"] for x in fake_litellm.calls[1]["messages"])
    assert "suggest a fix" in system and "NEVER suggest DISTINCT" in system
    assert FANOUT_SQL in user and "counts each order per item" in user
    assert "suggest" in r.latency_ms
    rec = next(t for t in r.trace if t["stage"] == "suggest")
    assert rec["suggestion"] == m.suggestion


def test_detection_prompt_unchanged_by_suggest(fake_litellm):
    fake_litellm.queue = [WARN, FIX]
    validate(FANOUT_SQL, suggest=True, **KW)
    with_suggest = fake_litellm.calls[0]["messages"]
    fake_litellm.calls.clear()
    fake_litellm.queue = [WARN]
    validate(FANOUT_SQL, **KW)
    assert fake_litellm.calls[0]["messages"] == with_suggest


def test_suggest_env_var(fake_litellm, monkeypatch):
    monkeypatch.setenv("QUERYGATE_SUGGEST", "1")
    fake_litellm.queue = [WARN, FIX]
    assert validate(FANOUT_SQL, **KW).messages[-1].suggestion.startswith("If amount is per order")
    fake_litellm.queue = [WARN]
    assert validate(FANOUT_SQL, suggest=False, **KW).messages[-1].suggestion is None   # kwarg wins


def test_suggest_null_or_bad_json_gives_no_suggestion(fake_litellm):
    for reply in ('{"suggestion": null}', '{"suggestion": "null"}', "not json"):
        fake_litellm.queue = [WARN, reply]
        r = validate(FANOUT_SQL, suggest=True, **KW)
        assert r.verdict == "warning" and r.messages[-1].suggestion is None


def test_suggest_call_failure_keeps_verdict(fake_litellm):
    fake_litellm.queue = [WARN, ConnectionError("network down")]
    r = validate(FANOUT_SQL, suggest=True, **KW)
    assert r.verdict == "warning" and r.messages[-1].suggestion is None
    assert "Suggested-fix call failed" in r.notice


def test_no_suggest_call_without_llm_warning(fake_litellm):
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok"})]
    r = validate("SELECT id FROM users", suggest=True, **KW)
    assert r.verdict == "valid" and len(fake_litellm.calls) == 1
    fake_litellm.calls.clear()
    fake_litellm.queue = [json.dumps({"isValidSQL": False, "summary": "Bad."})]
    validate("SELECT id FROM users", suggest=True, **KW)
    assert len(fake_litellm.calls) == 1


def test_no_suggest_call_when_llm_warning_repeats_rule(fake_litellm):
    fake_litellm.queue = [json.dumps({"isValidSQL": True, "summary": "ok", "warning": True,
                                      "warning_message": "Division by divisor may be zero."})]
    r = validate("SELECT total / divisor FROM payments", suggest=True, **KW)
    assert [m.source for m in r.messages] == ["rules"] and len(fake_litellm.calls) == 1


def test_rule_messages_have_no_suggestion(no_litellm):
    r = validate("SELECT total / divisor FROM payments", mode="rules", suggest=True)
    assert r.messages and all(m.suggestion is None for m in r.messages)
    cfg = r.trace[0]
    assert cfg["suggest"] is False and "needs the LLM" in cfg["suggest_reason"]


def test_suggestion_is_redacted(fake_litellm):
    fake_litellm.queue = [WARN, json.dumps({"suggestion": "Do not paste k-secret-123 here."})]
    r = validate(FANOUT_SQL, mode="llm", model="gemini/gemini-2.5-flash", api_key="k-secret-123", suggest=True)
    assert r.messages[-1].suggestion and "k-secret-123" not in r.messages[-1].suggestion
    assert "k-secret-123" not in json.dumps(r.trace)
