"""The prompts render their {sql_to_validate} / {error} placeholders the way the
benchmarked ADK version did, and JSON braces in the examples survive."""
import asyncio
from types import SimpleNamespace

import pytest

from querygate_spark.prompts import ERROR_INTERPRETER_PROMPT, MODEL_VALIDATOR_PROMPT, render

SQL = "SELECT name FROM users WHERE id = 7"
ERR = "Syntax error: Unexpected token"


def test_model_validator_prompt_substitutes_sql():
    out = render(MODEL_VALIDATOR_PROMPT, {"sql_to_validate": SQL})
    assert SQL in out and "{sql_to_validate}" not in out
    assert '"isValidSQL": false' in out  # JSON examples intact


def test_error_interpreter_prompt_substitutes_sql_and_error():
    out = render(ERROR_INTERPRETER_PROMPT, {"sql_to_validate": SQL, "error": ERR})
    assert SQL in out and ERR in out
    assert "{error}" not in out and "{sql_to_validate}" not in out


def test_missing_variable_raises_like_adk():
    with pytest.raises(KeyError):
        render("check {sql_to_validate}", {})


def test_non_identifier_braces_untouched():
    t = 'return {"isValidSQL": true} and {x y}'
    assert render(t, {"x": 1}) == t


def test_matches_adk_renderer_when_available():
    adk = pytest.importorskip("google.adk.utils.instructions_utils")
    ctx = SimpleNamespace(_invocation_context=SimpleNamespace(
        session=SimpleNamespace(state={"sql_to_validate": SQL, "error": ERR}, app_name="t", user_id="u", id="s"),
        artifact_service=None), agent_name="t")
    for prompt in (MODEL_VALIDATOR_PROMPT, ERROR_INTERPRETER_PROMPT):
        ours = render(prompt, {"sql_to_validate": SQL, "error": ERR})
        theirs = asyncio.run(adk.inject_session_state(prompt, ctx))
        assert ours == theirs
