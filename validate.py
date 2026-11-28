"""Command-line and importable wrapper around api.validate that works from
any checkout folder name (the repo folder may contain hyphens, so it cannot
be imported by name).

    python validate.py "SELECT id FROM users"

From Python, load this file by path and call validate(sql).
"""
import importlib.util
import json
import os
import sys

REPO = os.path.dirname(os.path.abspath(__file__))


def load_package(name: str = "querygate"):
    """Import the repo as a package called `name` and return it."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(
        name, os.path.join(REPO, "__init__.py"), submodule_search_locations=[REPO])
    mod = importlib.util.module_from_spec(spec)
    sys.modules[name] = mod
    spec.loader.exec_module(mod)
    return mod


def validate(sql: str, **kwargs) -> dict:
    load_package()
    from querygate.api import validate as _validate
    return _validate(sql, **kwargs)


if __name__ == "__main__":
    try:
        from dotenv import load_dotenv
        load_dotenv(os.path.join(REPO, ".env"))
    except ImportError:
        pass
    for q in sys.argv[1:]:
        print(json.dumps(validate(q), indent=2))
