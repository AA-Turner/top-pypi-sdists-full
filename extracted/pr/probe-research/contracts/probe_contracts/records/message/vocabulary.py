"""Who a message is from, how long it may be, and how far it got."""

from __future__ import annotations

from collections.abc import Mapping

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
    PROBE = "probe"  # the Probe team, one message to each person it is for (`Message.notice_id`)


#: Who sent it, as the chat's own person reads it.
SENDER_KIND_LABELS: Mapping[SenderKind, str] = {
    SenderKind.PERSON: "You",
    SenderKind.AGENT: "Your agent",
    SenderKind.COMPUTE: "Probe compute",
    SenderKind.SUPERVISOR: "A supervisor",
    SenderKind.THREAD: "A thread",
    SenderKind.PROBE: "The Probe team",
}


class MessageState(StrEnum):
    """A message as its sender sees it."""

    QUEUED = "queued"  # waiting, and its chat is listening (`check_in.LISTENING_SECONDS`)
    UNREACHABLE = "unreachable"  # waiting, and its chat is not listening
    RECEIVED = "received"  # the daemon put it in the agent's mailbox
    DELIVERED = "delivered"  # the agent was shown it
    EXPIRED = "expired"  # not shown to the agent while it could wait (received or not), or taken back


#: What a person reads of a message: the Probe team, and whose chat it is in.
MESSAGE_STATE_LABELS: Mapping[MessageState, str] = {
    MessageState.QUEUED: "Waiting",
    MessageState.UNREACHABLE: "Waiting",
    MessageState.RECEIVED: "Waiting, with an agent",
    MessageState.DELIVERED: "Shown",
    MessageState.EXPIRED: "Ended unread",
}
#: The person turned these messages off: in place of a state.
TURNED_OFF_WORD = "Turned off"


class MessageDecision(StrEnum):
    """What the agent says it does with a message (`probe session answer`). The first answer stands."""

    ACCEPT = "accept"  # it will do it
    DECLINE = "decline"  # it will not, or it is not needed here: always with a reason
    DONE = "done"


#: What a person reads of an agent's answer.
MESSAGE_DECISION_LABELS: Mapping[MessageDecision, str] = {
    MessageDecision.ACCEPT: "Will do it",
    MessageDecision.DECLINE: "Not needed",
    MessageDecision.DONE: "Done",
}
#: It was shown the message and said nothing.
NO_ANSWER_WORD = "No answer"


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
