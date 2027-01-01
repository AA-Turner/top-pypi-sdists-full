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

    QUEUED = "queued"  # waiting, and its chat is listening (`check_in.LISTENING_SECONDS`)
    UNREACHABLE = "unreachable"  # waiting, and its chat is not listening
    RECEIVED = "received"  # the daemon put it in the agent's mailbox
    DELIVERED = "delivered"  # the agent was shown it
    EXPIRED = "expired"  # not shown to the agent while it could wait (received or not)


class MessageRefusal(StrEnum):
    """Why a request about a chat's messages was refused: its `code`, and a chat's `refusal` in a check-in."""

    SESSION_NOT_FOUND = "SESSION_NOT_FOUND"
    SESSION_HAS_NO_OWNER = "SESSION_HAS_NO_OWNER"
    NOT_YOUR_SESSION = "NOT_YOUR_SESSION"
    WRONG_CREDENTIAL = "WRONG_CREDENTIAL"
    MESSAGE_NOT_FOUND = "MESSAGE_NOT_FOUND"
    DAEMON_INSTANCE_REQUIRED = "DAEMON_INSTANCE_REQUIRED"
    LEASE_LOST = "LEASE_LOST"
    ALREADY_ANSWERED = "ALREADY_ANSWERED"
