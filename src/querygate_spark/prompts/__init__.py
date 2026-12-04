"""The QueryGate prompts: the model validator and error interpreter (byte-identical
to the benchmarked versions), the optional fix suggester (0.6), and an
ADK-compatible renderer for their `{name}` placeholders."""
import re

from .error_interpreter import ERROR_INTERPRETER_PROMPT
from .fix_suggester import FIX_SUGGESTER_PROMPT
from .key_guesser import KEY_GUESSER_PROMPT
from .model_validator import MODEL_VALIDATOR_PROMPT

__all__ = ["MODEL_VALIDATOR_PROMPT", "ERROR_INTERPRETER_PROMPT", "FIX_SUGGESTER_PROMPT", "KEY_GUESSER_PROMPT", "render",
           "MODEL_VALIDATOR_DESCRIPTION", "ERROR_INTERPRETER_DESCRIPTION", "identity"]

# Agent descriptions used by the benchmarked ADK agents (ADK prepends an
# identity line built from name + description to the system instruction).
MODEL_VALIDATOR_NAME = "ModelBasedValidatorAgent"
MODEL_VALIDATOR_DESCRIPTION = ("Strict Spark SQL validator. Returns only structured JSON output. "
                               "Does not explain, repair, or interpret user queries.")
ERROR_INTERPRETER_NAME = "ErrorInterpreterAgent"
ERROR_INTERPRETER_DESCRIPTION = ("Strict error interpreter for SQL syntax errors. Analyzes provided SQL query and "
                                 "error message, returning only structured JSON output with clear syntax error "
                                 "explanation.")

# Same pattern and semantics as google.adk's state injection: a {...} group is
# replaced only when its content is a valid identifier present in `state`;
# anything else (e.g. JSON examples) is left untouched.
_TEMPLATE_VAR = re.compile(r"(?<![\$\{\\]){+[^{}]*}+")


def render(template: str, state: dict) -> str:
    def repl(m):
        name = m.group().lstrip("{").rstrip("}").strip()
        optional = name.endswith("?")
        name = name.removesuffix("?")
        if not name.isidentifier():
            return m.group()
        if name in state:
            v = state[name]
            return "" if v is None else str(v)
        if optional:
            return ""
        raise KeyError(f"Context variable not found: `{name}`")
    return _TEMPLATE_VAR.sub(repl, template)


def identity(name: str, description: str) -> str:
    """The identity line ADK adds in front of an agent's instruction."""
    return f'You are an agent. Your internal name is "{name}". The description about you is "{description}".'
