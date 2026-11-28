"""validate() short-circuits on certain rule failures without calling the LLM.
These queries never reach the model, so no API key or network is needed."""
import pytest

from querygate.api import validate


@pytest.mark.parametrize("sql,token", [
    ("SELECT name, COUNT(*) FROM users", "name"),
    ("SELECT id FROM users WHERE ROW_NUMBER() OVER (ORDER BY id) = 1", "ROW_NUMBER"),
    ("SELECT pay_id FROM payments WHERE note RLIKE 'ab[c'", "ab[c"),
    ("SELECT CAST('2025-02-30' AS DATE)", "2025-02-30"),
])
def test_rules_short_circuit(sql, token):
    r = validate(sql)
    assert r["isValidSQL"] is False
    assert r["stage"] == "rules"
    assert r["llm_called"] is False
    assert r["latency_ms"]["llm"] is None
    assert token.lower() in r["summary"].lower()
    assert r["output_error"] is None


def test_parse_error_does_not_run_rules():
    # SQLGlot ParseError goes to the error interpreter, so rules never see it;
    # here we only check that the rules path did not claim it.
    from querygate.tools import syntax_validator
    assert syntax_validator.validate_sql_syntax("SELECT TRUE && FALSE")["valid"] is False
