"""Interactive terminal sessions (2026-07-15) — the dock's `terminal` kind.

A real PTY running the user's shell, on this machine only. See
``docs/threat-model.md`` §9.8 for why the loopback condition is load-bearing and
``session.py`` for what the process supervision actually guarantees.
"""

from agntspace.terminal.session import (
    MAX_CONCURRENT_SESSIONS,
    TerminalSession,
    TerminalSessionLimit,
    TerminalUnavailable,
    active_session_count,
    default_shell,
)

__all__ = [
    "MAX_CONCURRENT_SESSIONS",
    "TerminalSession",
    "TerminalSessionLimit",
    "TerminalUnavailable",
    "active_session_count",
    "default_shell",
]
