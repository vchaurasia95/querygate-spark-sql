"""Result types returned by validate()."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Optional

VERDICTS = ("valid", "warning", "invalid", "error")
EXIT_CODES = {"valid": 0, "warning": 1, "invalid": 2, "error": 3}


@dataclass
class Message:
    source: str          # "parser" | "rules" | "llm"
    severity: str        # "invalid" | "warning" | "info"
    text: str
    rule: Optional[str] = None
    suggestion: Optional[str] = None   # LLM warnings only: a possible fix, not verified against any schema


@dataclass
class Result:
    verdict: str                          # valid | warning | invalid | error
    messages: list = field(default_factory=list)
    stage: Optional[str] = None           # parser | rules | model_validator | error_interpreter
    mode: str = "rules"                   # mode actually used: rules | llm
    model: Optional[str] = None           # LLM model used, if any
    llm_called: bool = False
    latency_ms: dict = field(default_factory=dict)
    raw: Optional[str] = None             # raw LLM response text, if any
    notice: Optional[str] = None          # e.g. "running rules-only: no API key found"
    error: Optional[str] = None
    trace: list = field(default_factory=list)   # per-stage records (always filled; no secret values)

    @property
    def is_valid(self) -> bool:
        """True for valid and warning (the query runs); False for invalid; None for error."""
        return None if self.verdict == "error" else self.verdict != "invalid"

    @property
    def summary(self) -> str:
        return " ".join(m.text for m in self.messages) if self.messages else "No problems found."

    @property
    def exit_code(self) -> int:
        return EXIT_CODES[self.verdict]

    def to_dict(self) -> dict:
        d = asdict(self)
        d["is_valid"] = self.is_valid
        return d
