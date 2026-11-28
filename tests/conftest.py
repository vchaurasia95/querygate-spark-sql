"""Load the repo as package "querygate" regardless of the folder name
(the checkout folder contains hyphens, so it cannot be imported by name)."""
import importlib.util
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if "querygate" not in sys.modules:
    spec = importlib.util.spec_from_file_location(
        "querygate", os.path.join(REPO, "__init__.py"),
        submodule_search_locations=[REPO])
    mod = importlib.util.module_from_spec(spec)
    sys.modules["querygate"] = mod
    spec.loader.exec_module(mod)
