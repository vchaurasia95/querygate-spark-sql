"""The v0.1 pipeline, reproduced the way the v0.1 pilot ran it.

Loads the CoordinatorAgent, the SQLGlot tool and the prompts from a checkout
of tag v0.1-baseline (e.g. a git worktree) WITHOUT executing its agent.py,
and rebuilds the two LlmAgents with the generation config v0.1 intended
(temperature 0, top_p 0.9, top_k 1, JSON). The tag's own agent.py passes a
vertexai GenerationConfig that ADK silently drops, so running it as-is
would measure an unintended configuration.

Known v0.1 behaviors kept on purpose: prompt placeholders
{{session.state.*}} are not substituted by ADK, and SQLGlot crashes (e.g.
IndexError) propagate as pipeline exceptions.
"""
import asyncio
import contextlib
import io
import os
import sys
import time
import types as pytypes
import uuid

_PKG = "qg_v01"


def _load(code_dir):
    if _PKG in sys.modules:
        return sys.modules[_PKG]
    pkg = pytypes.ModuleType(_PKG)
    pkg.__path__ = [code_dir]   # do not execute the tag's __init__/agent.py
    sys.modules[_PKG] = pkg
    return pkg


def make_validate(code_dir):
    _load(code_dir)
    import importlib
    coord = importlib.import_module(f"{_PKG}.custom_agent.coordinator_agent")
    sv = importlib.import_module(f"{_PKG}.tools.syntax_validator")
    mv_prompt = importlib.import_module(f"{_PKG}.requirements.model_validator").MODEL_VALIDATOR_PROMPT
    ei_prompt = importlib.import_module(f"{_PKG}.requirements.error_interpreter").ERROR_INTERPRETER_PROMPT

    from google.adk.agents import LlmAgent
    from google.adk.runners import Runner
    from google.adk.sessions import InMemorySessionService
    from google.genai import types

    cfg = types.GenerateContentConfig(temperature=0.0, top_p=0.9, top_k=1,
                                      response_mime_type="application/json")
    stages = {"ModelBasedValidatorAgent": "model_validator",
              "ErrorInterpreterAgent": "error_interpreter"}
    original = sv.validate_sql_syntax

    async def _run(sql):
        timing = {}

        def timed(q):
            t0 = time.perf_counter()
            with contextlib.redirect_stdout(io.StringIO()):
                out = original(q)
            timing["parser_ms"] = (time.perf_counter() - t0) * 1000
            timing["llm_start"] = time.perf_counter()
            timing["parser"] = out
            return out

        coord.validate_sql_syntax = timed
        mv = LlmAgent(name="ModelBasedValidatorAgent", model="gemini-2.5-flash",
                      instruction=mv_prompt, description="Strict Spark SQL validator.",
                      output_key="model_agent_result", generate_content_config=cfg)
        ei = LlmAgent(name="ErrorInterpreterAgent", model="gemini-2.5-flash",
                      instruction=ei_prompt, description="Strict error interpreter.",
                      generate_content_config=cfg)
        agent = coord.CoordinatorAgent(name="CoordinatorAgent", model_validator_agent=mv,
                                       error_intepreter_agent=ei, sub_agents=[mv, ei])
        svc = InMemorySessionService()
        sid = str(uuid.uuid4())
        await svc.create_session(app_name="v01", user_id="bench", session_id=sid, state={})
        runner = Runner(agent=agent, app_name="v01", session_service=svc)
        msg = types.Content(role="user", parts=[types.Part(text=sql)])
        final_text, author = None, None
        t0 = time.perf_counter()
        with contextlib.redirect_stdout(io.StringIO()):
            async for ev in runner.run_async(user_id="bench", session_id=sid, new_message=msg):
                if ev.author in stages and ev.content and ev.content.parts and not ev.partial:
                    txt = "".join(p.text or "" for p in ev.content.parts
                                  if not getattr(p, "thought", False))
                    if txt.strip():
                        final_text, author = txt, ev.author
        t_end = time.perf_counter()
        return {
            "stage": stages.get(author),
            "parser_valid": timing.get("parser", {}).get("valid"),
            "parser_message": timing.get("parser", {}).get("message"),
            "latency_ms": {
                "parser": timing.get("parser_ms"),
                "llm": (t_end - timing["llm_start"]) * 1000 if "llm_start" in timing else None,
                "total": (t_end - t0) * 1000,
            },
            "raw_response": final_text,
        }

    def validate(sql):
        return asyncio.run(_run(sql))

    return validate
