"""QueryGate for Spark SQL: check Spark SQL before it runs.

    from querygate_spark import validate
    result = validate("SELECT name, COUNT(*) FROM users")
    result.verdict      # "invalid"
    result.messages     # [Message(source="rules", ...)]
"""
__version__ = "0.5.0"

from .core import validate  # noqa: E402
from .result import Message, Result  # noqa: E402

__all__ = ["validate", "Result", "Message", "__version__"]
