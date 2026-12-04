"""Make the src/ layout importable without installing, and give tests a
fake `litellm` module so nothing ever touches the network."""
import os
import sys
import types

import pytest

SRC = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")
if SRC not in sys.path:
    sys.path.insert(0, SRC)


@pytest.fixture(autouse=True)
def _no_dotenv(monkeypatch):
    """Never load a real .env (e.g. the repo's) during tests; dotenv tests opt back in."""
    monkeypatch.setenv("QUERYGATE_DOTENV", "0")
    monkeypatch.delenv("QUERYGATE_ENV_FILE", raising=False)
    from querygate_spark import dotenv
    dotenv._reset_for_tests()
    yield
    dotenv._reset_for_tests()


class FakeLiteLLM(types.ModuleType):
    """Records calls; returns queued responses (str) or raises queued exceptions."""

    def __init__(self):
        super().__init__("litellm")
        self.calls, self.queue = [], []
        self.keys_ok = True
        self.usage = None  # e.g. {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15}

    def completion(self, **kwargs):
        self.calls.append(kwargs)
        item = self.queue.pop(0) if self.queue else '{"isValidSQL": true, "summary": "ok"}'
        if isinstance(item, Exception):
            raise item
        msg = types.SimpleNamespace(content=item)
        usage = types.SimpleNamespace(**self.usage) if self.usage else None
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)], usage=usage)

    def validate_environment(self, model=None):
        return {"keys_in_environment": self.keys_ok, "missing_keys": [] if self.keys_ok else ["FAKE_API_KEY"]}


@pytest.fixture
def fake_litellm(monkeypatch):
    fake = FakeLiteLLM()
    monkeypatch.setitem(sys.modules, "litellm", fake)
    for var in ("QUERYGATE_MODEL", "QUERYGATE_MODE", "QUERYGATE_API_KEY", "QUERYGATE_API_BASE",
                "QUERYGATE_TIMEOUT", "QUERYGATE_SUGGEST", "QUERYGATE_INFER_KEYS"):
        monkeypatch.delenv(var, raising=False)
    return fake


@pytest.fixture
def no_litellm(monkeypatch):
    """Simulate a core-only install (litellm not importable)."""
    monkeypatch.setitem(sys.modules, "litellm", None)
    for var in ("QUERYGATE_MODEL", "QUERYGATE_MODE", "QUERYGATE_API_KEY", "QUERYGATE_API_BASE", "QUERYGATE_SUGGEST"):
        monkeypatch.delenv(var, raising=False)
