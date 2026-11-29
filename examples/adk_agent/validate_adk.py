"""Optional example: the original Google ADK runtime of QueryGate (v0.4 logic).

The library itself (querygate_spark) uses LiteLLM and does not depend on ADK.
This example keeps the ADK agent (root_agent) for `adk web` / `adk run` and an
ADK-based validate(), sharing prompts, parser and rules with the library.

    pip install querygate-spark google-adk python-dotenv
    python examples/adk_agent/validate_adk.py "SELECT id FROM users"
    adk web examples/adk_agent      # agent name: querygate_adk
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
for p in (HERE, os.path.join(REPO, "src")):  # querygate_adk package + an uninstalled querygate_spark
    if p not in sys.path:
        sys.path.insert(0, p)


def validate(sql, **kwargs):
    from querygate_adk.api import validate as _validate
    return _validate(sql, **kwargs)


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(REPO, ".env"))
    except ImportError:
        pass
    for q in sys.argv[1:]:
        print(json.dumps(validate(q), indent=2, default=str))
