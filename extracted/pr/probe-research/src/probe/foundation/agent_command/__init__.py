"""agent_command: how an agent spells the Probe CLI in the commands a message tells it to run, and a person the same."""

from .agent_command import (
    AGENT_COMMAND,
    SIGN_IN_AGAIN_COMMAND,
    SIGN_IN_AGAIN_HINT,
    SIGN_IN_COMMAND,
    SIGN_IN_HINT,
    TURN_ON_HINT,
    make_sign_in_hint,
    to_person_commands,
)

__all__ = ["AGENT_COMMAND", "SIGN_IN_AGAIN_COMMAND", "SIGN_IN_AGAIN_HINT", "SIGN_IN_COMMAND", "SIGN_IN_HINT",
           "TURN_ON_HINT", "make_sign_in_hint", "to_person_commands"]
