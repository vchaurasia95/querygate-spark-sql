"""The prompts must render through ADK's state templating: {sql_to_validate}
and {error} are substituted, and literal JSON braces in the examples survive
(ADK leaves any {...} group whose content is not an identifier untouched)."""
import asyncio
from types import SimpleNamespace

from google.adk.utils.instructions_utils import inject_session_state

from querygate.requirements.error_interpreter import ERROR_INTERPRETER_PROMPT
from querygate.requirements.model_validator import MODEL_VALIDATOR_PROMPT

SQL = "SELECT name FROM users WHERE id = 7"
ERR = "Syntax error: Unexpected token"


def _render(template, state):
    ctx = SimpleNamespace(
        _invocation_context=SimpleNamespace(
            session=SimpleNamespace(state=state, app_name="t", user_id="u", id="s"),
            artifact_service=None),
        agent_name="test")
    return asyncio.run(inject_session_state(template, ctx))


def test_model_validator_prompt_substitutes_sql():
    out = _render(MODEL_VALIDATOR_PROMPT, {"sql_to_validate": SQL})
    assert SQL in out
    assert "{sql_to_validate}" not in out
    assert "session.state" not in out
    assert '"isValidSQL": false' in out  # JSON examples intact


def test_error_interpreter_prompt_substitutes_sql_and_error():
    out = _render(ERROR_INTERPRETER_PROMPT, {"sql_to_validate": SQL, "error": ERR})
    assert SQL in out and ERR in out
    assert "{error}" not in out and "{sql_to_validate}" not in out
    assert '"isValidSQL": false' in out
