"""Parse a ``/<skill_id>`` skill command out of message text.

Both the runtime trigger and the train-time button check use this one parser,
so they agree on which text has the command shape.
"""

from __future__ import annotations

from rasa.core.channels.constants import RESERVED_SKILL_COMMAND_IDS

_COMMAND_PREFIX = "/"


def parse_skill_trigger(text: str) -> str | None:
    """Return the folder id when *text* is exactly ``/<skill_id>``.

    Surrounding whitespace is ignored. The id is the single token after one
    leading slash, compared case-sensitively, so ``/greet please`` and
    ``/skill greet`` are ordinary text. ``/session_start``,
    ``/session_end``, and ``/silence_timeout`` are engine messages, not
    skill commands.

    Args:
        text: User-message text as the channel delivered it.

    Returns:
        The folder id, or ``None`` when *text* is not a skill command.
    """
    stripped = text.strip()
    if not stripped.startswith(_COMMAND_PREFIX):
        return None
    skill_id = stripped[len(_COMMAND_PREFIX) :]
    if (
        not skill_id
        or skill_id in RESERVED_SKILL_COMMAND_IDS
        or any(char.isspace() or char == "/" for char in skill_id)
    ):
        return None
    return skill_id
