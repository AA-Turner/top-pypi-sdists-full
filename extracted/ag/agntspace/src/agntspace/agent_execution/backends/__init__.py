"""Vendor runtime adapters.

Adapters in this package are inert until application composition explicitly
registers a backend whose compatibility and isolation evidence passed.
"""

from agntspace.agent_execution.backends.claude_code import (
    ClaudeCodeAgentExecutionBackend,
    ClaudeCodeCompatibility,
    ClaudeCodeTransport,
)
from agntspace.agent_execution.backends.codex import (
    CodexAgentExecutionBackend,
    CodexCompatibility,
    CodexTransport,
)

__all__ = [
    "ClaudeCodeAgentExecutionBackend",
    "ClaudeCodeCompatibility",
    "ClaudeCodeTransport",
    "CodexAgentExecutionBackend",
    "CodexCompatibility",
    "CodexTransport",
]
