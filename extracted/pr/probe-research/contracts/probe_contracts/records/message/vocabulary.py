"""Who a message is from, how long it may be, and how far it got."""

from __future__ import annotations

from ...compat import StrEnum

#: The longest message, in characters, wherever it is said.
MAX_MESSAGE_CHARS = 2_000


class SenderKind(StrEnum):
    """Who the agent is told sent it (A26): the person, or one of their agents."""

    PERSON = "person"
    AGENT = "agent"
    COMPUTE = "compute"  # Probe compute, about a GPU job of the session (experiment)
    SUPERVISOR = "supervisor"  # one of the team's supervisors, by name (0549, `supervisors.py`)
    THREAD = "thread"  # a comment on a research thread the session is part of (0791)


class MessageState(StrEnum):
    """A message as its sender sees it."""

    QUEUED = "queued"  # waiting, and a daemon polled within DAEMON_SEEN_WINDOW
    UNREACHABLE = "unreachable"  # waiting, and no daemon polled within it
    RECEIVED = "received"  # the daemon put it in the agent's mailbox
    DELIVERED = "delivered"  # the agent was shown it
    EXPIRED = "expired"  # not shown to the agent within MESSAGE_TTL (received or not)
