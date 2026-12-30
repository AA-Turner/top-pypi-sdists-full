"""Text a coding agent writes into the person's own turn. No event marks it, so it is told apart by how it opens."""

from __future__ import annotations

#: What Claude Code writes when the person breaks into a running turn.
INTERRUPT_PREFIX = "[Request interrupted by user"
#: A `!command` turn: the person ran a shell command, they did not ask for work.
SHELL_INPUT_PREFIX = "<bash-input>"
#: Every opening: none of these turns is a prompt.
HARNESS_TEXT_PREFIXES = (
    INTERRUPT_PREFIX,
    "A session-scoped Stop hook is now active",
    "Stop hook feedback:",
    "Goal check-in:",
    "(Re-invocation of /",
    "Caveat: The messages below were generated",
    "This session is being continued from a previous conversation",
    "# AGENTS.md instructions",
    SHELL_INPUT_PREFIX,
    "<bash-stdout>",
    "<bash-stderr>",
    "<local-command-stdout>",
    "<local-command-stderr>",
)
