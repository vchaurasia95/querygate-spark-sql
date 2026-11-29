"""Builds the QueryGate agents. Import-safe: no sessions, runners or logging
configuration are created at import time."""
from google.adk.agents import LlmAgent
from google.genai import types

from .custom_agent.coordinator_agent import CoordinatorAgent
from querygate_spark.prompts import error_interpreter, model_validator

MODEL = "gemini-2.5-flash"

# Must be a google.genai GenerateContentConfig: a vertexai GenerationConfig is
# silently coerced by ADK into an empty config, dropping every setting below.
GENERATION_CONFIG = types.GenerateContentConfig(
    temperature=0.0,                        # strict, deterministic output
    top_p=0.9,
    top_k=1,
    response_mime_type="application/json",  # enforce JSON
)


def build_agents(model: str = MODEL, before_model_callback=None):
    """Return (model_validator_agent, error_interpreter_agent)."""
    model_validator_agent = LlmAgent(
        name="ModelBasedValidatorAgent",
        model=model,
        instruction=model_validator.MODEL_VALIDATOR_PROMPT,
        description="Strict Spark SQL validator. Returns only structured JSON output. Does not explain, repair, or interpret user queries.",
        output_key="model_agent_result",
        generate_content_config=GENERATION_CONFIG,
        before_model_callback=before_model_callback,
    )
    error_interpreter_agent = LlmAgent(
        name="ErrorInterpreterAgent",
        model=model,
        instruction=error_interpreter.ERROR_INTERPRETER_PROMPT,
        description="Strict error interpreter for SQL syntax errors. Analyzes provided SQL query and error message, returning only structured JSON output with clear syntax error explanation.",
        generate_content_config=GENERATION_CONFIG,
        before_model_callback=before_model_callback,
    )
    return model_validator_agent, error_interpreter_agent


def build_coordinator(model: str = MODEL, before_model_callback=None) -> CoordinatorAgent:
    mv, ei = build_agents(model, before_model_callback)
    return CoordinatorAgent(
        name="CoordinatorAgent",
        model_validator_agent=mv,
        error_intepreter_agent=ei,
        sub_agents=[mv, ei],
    )
