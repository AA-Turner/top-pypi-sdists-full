"""ClientMessage: what the server tells a client and its coding agent (a refusal or a staff notice),
one vocabulary for the server, the SDK/CLI, the tap, the hooks and the dashboard."""

from __future__ import annotations

from collections.abc import Mapping
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from ..compat import StrEnum
from ..records import Record
from ..records.message import MAX_MESSAGE_CHARS, MessageDecision, MessageState
from ..records.team import Team

#: The longest sentence a message carries; a staff override is held to it too. One for people's agents
#: (`NoticeDelivery.UNTIL_READ`) may be as long as any message: `MAX_MESSAGE_CHARS`.
MAX_TEXT_LENGTH = 500


class Severity(StrEnum):
    """How hard the message stops the client: every refusal is `blocking`."""

    BLOCKING = "blocking"
    WARNING = "warning"
    INFO = "info"


class Action(StrEnum):
    """What the person should do next; each client words its own line for it."""

    UPDATE = "update"
    REINSTALL = "reinstall"
    CONTACT_SUPPORT = "contact_support"
    NONE = "none"


class Audience(StrEnum):
    """Who the sentence is written for."""

    PERSON = "person"
    AGENT = "agent"
    BOTH = "both"


class MessageCode(StrEnum):
    """The wire `code`s a client may key on. OPEN on the wire: an unknown code still shows its text."""

    CLIENT_TOO_OLD = "client_too_old"
    WORKSPACE_REQUIRED = "workspace_required"
    # A batch the server accepted (202) and refused once it applied it: listed on the run (I15d).
    DATA_REFUSED = "data_refused"
    # A tenant's queued data is over its share of the ingest queue: resend after Retry-After (I16).
    INGEST_BACKLOG = "ingest_backlog"
    # A 401 for a key that ended for good (revoked, its machine removed, its team or account deleted,
    # expired, its owner left the team): the `message_id` says which. A bare 401 explains nothing.
    CREDENTIAL_ENDED = "credential_ended"
    # A 401 for a `machine` key sent from a computer that is not its own (or naming none, once the
    # server requires it). Never "ended": the key is still that computer's live sign-in. The body
    # also carries `machine_name` and `machine_id_prefix` (8 chars) of the key's own computer.
    CREDENTIAL_WRONG_MACHINE = "credential_wrong_machine"
    # A staff notice's codes (non-blocking).
    UPDATE_RECOMMENDED = "update_recommended"
    MAINTENANCE = "maintenance"
    INCIDENT = "incident"
    ANNOUNCEMENT = "announcement"


class NoticeDelivery(StrEnum):
    """How a staff message reaches people."""

    SHOWN = "shown"  # every client it names shows it, for as long as it runs
    UNTIL_READ = "until_read"  # one agent of each person is shown it, once


class NoticeState(StrEnum):
    """Where a staff message is in its time."""

    SCHEDULED = "scheduled"  # it starts later
    RUNNING = "running"
    ENDED = "ended"  # nobody new is shown it


#: What staff read for each.
NOTICE_STATE_LABELS: Mapping[NoticeState, str] = {
    NoticeState.SCHEDULED: "Scheduled",
    NoticeState.RUNNING: "Running",
    NoticeState.ENDED: "Ended",
}


class NoticeReach(BaseModel):
    """How far an `until_read` message got, each number in people. Every person is in exactly one of
    `queued`, `received`, `delivered`, `expired` (`MessageState`) and `turned_off`."""

    people: int = 0
    teams: int = 0
    # Waiting: no agent has it.
    queued: int = 0
    # With one agent, which was not shown it yet.
    received: int = 0
    # An agent was shown it, or answered it.
    delivered: int = 0
    # It ended unread.
    expired: int = 0
    # The person turned Probe's messages off.
    turned_off: int = 0
    # Of `delivered`, what the agents answered (`MessageDecision`). Most answer nothing.
    accept: int = 0
    decline: int = 0
    done: int = 0
    # `queued` and `received` together: whom an end takes it back from.
    waiting: int = 0
    # Of `delivered`, those whose agent answered nothing.
    unanswered: int = 0


class AnswerReasonState(StrEnum):
    """What can be said of why an agent answered an `until_read` message as it did."""

    GIVEN = "given"  # `answer_reason` has its words
    NONE = "none"  # it gave no reason
    ERASED = "erased"  # its chat was erased, and its words with it
    UNREADABLE = "unreadable"  # its team's database does not answer now


#: What staff read for each; for a given one, its words.
ANSWER_REASON_STATE_LABELS: Mapping[AnswerReasonState, str] = {
    AnswerReasonState.GIVEN: "Given",
    AnswerReasonState.NONE: "No reason given",
    AnswerReasonState.ERASED: "Its chat was deleted",
    AnswerReasonState.UNREADABLE: "Unavailable right now",
}


class NoticePerson(BaseModel):
    """One person an `until_read` message may be for."""

    user_id: UUID
    name: str | None = None
    email: str
    # Their teams the message is for; empty once they left them all.
    team_ids: list[str]


class NoticeTeam(Team.project("customer_id", "display_name")):
    """One team an `until_read` message may be for."""

    people: int


class NoticeRecipient(NoticePerson):
    """One person an `until_read` message is for, and how far it got with them."""

    state: MessageState
    is_turned_off: bool = False
    read_at: datetime | None = None
    answer: MessageDecision | None = None
    answer_reason: str | None = None
    # None until an agent answered.
    answer_reason_state: AnswerReasonState | None = None
    answered_at: datetime | None = None


class ClientMessage(Record):
    """One message from the server: a refusal, or a staff notice. What a client is sent of it: `ClientMessageOut`."""

    # A floor is a minimum version; the sentence Probe set is a staff override.

    message_id: str
    # A MessageCode value, typed `str` so a client parses a code it does not know yet.
    code: str
    severity: Severity
    action: Action
    audience: Audience
    text: str = Field(max_length=MAX_MESSAGE_CHARS)
    # The release that has the replacement; None when no update lifts it.
    min_version: str | None = None
    # Bumped when a notice's content changes; always 0 for a refusal.
    revision: int = 0
    # Only on our own docs domain (the server refuses any other link).
    docs_url: str | None = None
    delivery: NoticeDelivery = NoticeDelivery.SHOWN
    # The people an `until_read` message is for; empty: its teams, or with none of those either, everyone.
    user_ids: list[UUID] = Field(default_factory=list)
    # Those of `user_ids` who still have an account, by email.
    people: list[NoticePerson] = Field(default_factory=list)
    # The teams an `until_read` message names, by id, with how many people it is for in each now.
    teams: list[NoticeTeam] = Field(default_factory=list)
    # None for a refusal: it has no time.
    state: NoticeState | None = None
    # None unless it is `until_read`.
    reach: NoticeReach | None = None
    # When it was first sent; None for a refusal. An id may be used again after a delete: this tells the two apart.
    created_at: datetime | None = None


class SeenNotice(ClientMessage.project("revision", "created_at", revision=(int, ...), created_at=(datetime, ...))):
    """Which notice, in which state, somebody read: a write on it is refused once either differs."""


_SENT_FIELDS = ("message_id", "code", "severity", "action", "audience", "text", "min_version", "revision", "docs_url")


class ClientMessageOut(ClientMessage.project(*_SENT_FIELDS, text=(str, Field(max_length=MAX_TEXT_LENGTH)))):
    """One message as a client is sent it: a stable id, the code clients key on, and the sentence to show.

    `message_id` names the message (several share a `code`: every minimum-version check answers
    `client_too_old`); `text` is the server's current sentence: one Probe set for now, or the default.
    """


class ClientRefusalBody(BaseModel):
    """The FLAT body of a refusal: `detail` stays the plain sentence, so a client older than the
    other keys still prints it. `min_version` and `docs_url` are absent when unset."""

    detail: str
    code: str
    min_version: str | None = None
    message_id: str
    action: Action
    severity: Severity
    docs_url: str | None = None


class ClientMessageList(BaseModel):
    """`GET /v1/client/messages`: the notices that apply to the caller now. `set_revision` is the
    `X-Probe-Notices` value for this set (None when it is empty); refetch when the header differs."""

    set_revision: str | None = None
    messages: list[ClientMessageOut]
