"""The mark an agent ends what it writes on GitHub with, so that its own writing does not come back to it.

GitHub sends a webhook for everything written on a repository, the agent's own comments included, and nothing in it
says which account is the agent's: the agent comments as the user whose GitHub connector it uses. So the agent ends
each comment, review and description it writes with a hidden mark, an HTML comment with its name that GitHub does not
show, and the built-ins drop the events that carry it.
"""

from __future__ import annotations

import re
from typing import Final

# Only these characters in the name: the mark is a quoted string in a jmespath expression, and an HTML comment.
_UNSAFE: Final = re.compile(r"[^A-Za-z0-9_.-]+")


def agent_marker(agent_name: str) -> str:
    """The hidden mark the agent named ``agent_name`` ends what it writes on GitHub with.

    The built-in GitHub inbounds drop a comment or a review that contains it, and a pull request or an issue opened
    with it in its description. Each agent has its own: an agent still receives what other agents write.

    Args:
        agent_name: The agent's ``name``.

    Returns:
        An HTML comment, such as ``<!-- mistral-agent:my-agent -->``, which GitHub does not show.
    """
    return f"<!-- mistral-agent:{_UNSAFE.sub('-', agent_name)} -->"


def marker_instruction(agent_name: str) -> str:
    """The instruction that tells the agent named ``agent_name`` to end what it writes on GitHub with its mark.

    Every session of an agent that declares a GitHub built-in starts with it, among the agent's keyed
    instructions, and the built-ins' default handlers repeat it in each prompt they send.

    Args:
        agent_name: The agent's ``name``.
    """
    return (
        "End every comment and review you write on GitHub, and the description of every pull request or issue you"
        " open, with this hidden mark, on a line of its own, so that what you write does not come back to you as a"
        f" new event. Never add it to text someone else wrote.\n{agent_marker(agent_name)}"
    )


def not_marked(marker: str) -> str:
    """The jmespath condition that an event carries no ``marker``: in a comment's or a review's body, or in the
    description of a pull request or an issue being opened, reopened or marked as ready for review.

    Only on those actions for a pull request or an issue: the later events of one the agent opened, such as a push or
    a merge, still reach it. A missing body counts as empty, since ``contains`` fails on null and a failed condition
    matches nothing.
    """
    text = (
        "((comment || review).body"
        " || (contains(['opened', 'reopened', 'ready_for_review'], action) && (pull_request || issue).body) || '')"
    )
    return f"!contains({text}, '{marker}')"


__all__ = ["agent_marker", "marker_instruction", "not_marked"]
