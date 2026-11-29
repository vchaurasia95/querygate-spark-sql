"""ADK entry point: exposes root_agent for `adk web` / `adk run`.

Agents are built in pipeline.py. For programmatic use, prefer api.validate().
"""
import json
import logging

from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from .pipeline import GENERATION_CONFIG as validation_generation_config  # noqa: F401
from .pipeline import build_agents
from .custom_agent.coordinator_agent import CoordinatorAgent

logger = logging.getLogger(__name__)

APP_NAME = "sql_validator_app"
USER_ID = "12345"
SESSION_ID = "123344"

model_validator_agent, error_interpreter_agent = build_agents()

coordinator_agent = CoordinatorAgent(
    name="CoordinatorAgent",
    model_validator_agent=model_validator_agent,
    error_intepreter_agent=error_interpreter_agent,
    sub_agents=[model_validator_agent, error_interpreter_agent],
)

root_agent = coordinator_agent

# Created lazily by call_agent so importing this module has no side effects.
_session_service = None
_runner = None


async def _get_runner():
    global _session_service, _runner
    if _runner is None:
        _session_service = InMemorySessionService()
        await _session_service.create_session(
            app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID, state={})
        _runner = Runner(agent=coordinator_agent, app_name=APP_NAME,
                         session_service=_session_service)
    return _runner


async def call_agent(user_input_topic: str):
    """Run one query through the coordinator and print the final response."""
    runner = await _get_runner()
    content = types.Content(role='user', parts=[types.Part(text=f"{user_input_topic}")])

    final_response = "No final response captured."
    async for event in runner.run_async(user_id=USER_ID, session_id=SESSION_ID,
                                        new_message=content):
        if event.is_final_response() and event.content and event.content.parts:
            logger.info(f"Potential final response from [{event.author}]: {event.content.parts[0].text}")
            final_response = event.content.parts[0].text

    print("\n--- Agent Interaction Result ---")
    print("Agent Final Response: ", final_response)

    final_session = await _session_service.get_session(
        app_name=APP_NAME, user_id=USER_ID, session_id=SESSION_ID)
    print("Final Session State:")
    print(json.dumps(final_session.state, indent=2, default=str))
    print("-------------------------------\n")
