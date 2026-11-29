"""validate() short-circuits on certain rule failures without calling the LLM,
and runs fully offline in rules mode."""
import pytest

from querygate_spark import validate


@pytest.mark.parametrize("sql,token", [
    ("SELECT name, COUNT(*) FROM users", "name"),
    ("SELECT id FROM users WHERE ROW_NUMBER() OVER (ORDER BY id) = 1", "ROW_NUMBER"),
    ("SELECT pay_id FROM payments WHERE note RLIKE 'ab[c'", "ab[c"),
    ("SELECT CAST('2025-02-30' AS DATE)", "2025-02-30"),
])
def test_rules_short_circuit_in_llm_mode(fake_litellm, sql, token):
    r = validate(sql, mode="llm", model="gemini/gemini-2.5-flash", api_key="k")
    assert r.verdict == "invalid" and r.stage == "rules"
    assert r.llm_called is False and fake_litellm.calls == []
    assert token.lower() in r.summary.lower()
    assert all(m.source == "rules" for m in r.messages)


def test_rules_mode_offline(no_litellm):
    r = validate("SELECT TRUE && FALSE", mode="rules")
    assert r.verdict == "invalid" and r.stage == "parser"
    assert "\x1b[" not in r.summary  # ANSI codes stripped from the parser message
    assert validate("SELECT id FROM users", mode="rules").verdict == "valid"
    w = validate("SELECT total / divisor FROM payments", mode="rules")
    assert w.verdict == "warning" and w.messages[0].rule == "division_may_fail"
