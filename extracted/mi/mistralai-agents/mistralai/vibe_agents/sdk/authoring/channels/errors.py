"""``ChannelError``: why a session could not add, list, remove or replace one of its inbounds or outbounds."""

from __future__ import annotations

from enum import StrEnum

from mistralai.vibe_agents.sdk.authoring.errors import AgentsError
from mistralai.vibe_agents.sdk.authoring.tool_errors import ToolError
from mistralai.vibe_agents.session_workflow.session_inbounds import (
    ChannelRefusal,
    ChannelRefusalCode,
    WorkflowChannelRefusalCode,
)
from mistralai.vibe_agents.session_workflow.session_outbounds import SESSION_OUTBOUNDS_MAX


class ChannelErrorCode(StrEnum):
    """Why ``ChannelError`` was raised: the value of its ``code``.

    ``ChannelError.code`` is a ``str``: a newer control plane may send a code this list does not have yet.
    """

    CHANNELS_DISABLED = ChannelRefusalCode.CHANNELS_DISABLED.value
    """Session-level inbounds are not enabled for this workspace."""
    CHILD_SESSION = ChannelRefusalCode.CHILD_SESSION.value
    """Only a root session can have inbounds: not a subagent's session."""
    SHARED_WORKER = ChannelRefusalCode.SHARED_WORKER.value
    """The agent is deployed without code of its own: only an agent deployed with its code can have inbounds."""
    BUILTIN_AGENT = ChannelRefusalCode.BUILTIN_AGENT.value
    """A built-in agent cannot have inbounds."""
    USER_IDENTITY = ChannelRefusalCode.USER_IDENTITY.value
    """The agent acts as the session's user: an event would prompt it with that user's credentials, or a click on an
    interactive outbound's card approve a tool that runs with them."""
    ENCRYPTED_SESSION = ChannelRefusalCode.ENCRYPTED_SESSION.value
    """The session's content is encrypted: an encrypted session cannot have inbounds or outbounds."""
    NO_TRIGGER_CREATOR = ChannelRefusalCode.NO_TRIGGER_CREATOR.value
    """The agent was served or deployed with a workspace API key, so no one creates its inbounds' triggers."""
    WEBHOOK_UNUSABLE = ChannelRefusalCode.WEBHOOK_UNUSABLE.value
    """The inbound's or outbound's webhook is not a workspace-owned webhook of the agent's workspace."""
    SESSION_CAP = ChannelRefusalCode.SESSION_CAP.value
    """The session has as many inbounds as it may."""
    AGENT_CAP = ChannelRefusalCode.AGENT_CAP.value
    """The agent's sessions have as many inbounds as they may, all together."""
    RATE_LIMITED = ChannelRefusalCode.RATE_LIMITED.value
    """The session changed its inbounds too often in the last minute."""
    SESSION_ENDED = ChannelRefusalCode.SESSION_ENDED.value
    """The session has ended."""
    WORKER_UNSUPPORTED = ChannelRefusalCode.WORKER_UNSUPPORTED.value
    """The agent's worker runs an SDK too old for session-level inbounds."""
    TOO_LARGE = ChannelRefusalCode.TOO_LARGE.value
    """The inbound or outbound, or the list a session starts with, is too large."""
    NON_DEFAULT_VERSION = ChannelRefusalCode.NON_DEFAULT_VERSION.value
    """The session runs a non-default version of its agent: inbounds belong to the version its name resolves to."""
    ROUTE_TAKEN = ChannelRefusalCode.ROUTE_TAKEN.value
    """Another session, or another callback of this session, holds an open card with this key."""
    UNKNOWN_CLASS = WorkflowChannelRefusalCode.UNKNOWN_CLASS.value
    """The inbound's or outbound's class is not one the agent's worker knows."""
    INVALID_MATCH = WorkflowChannelRefusalCode.INVALID_MATCH.value
    """The inbound's ``match``, or the outbound's ``interactive``, is not a jmespath expression that parses."""
    RULE_NOT_SESSION = WorkflowChannelRefusalCode.RULE_NOT_SESSION.value
    """The inbound's session rule is not ``channels.this_session()``."""
    ID_CONFLICT = WorkflowChannelRefusalCode.ID_CONFLICT.value
    """The session has another inbound, or outbound, with this ID."""
    DECLARED_ID = WorkflowChannelRefusalCode.DECLARED_ID.value
    """The agent declares an inbound, or outbound, with this ID, or one with this ID started the session."""
    TOO_MANY_OUTBOUNDS = WorkflowChannelRefusalCode.TOO_MANY_OUTBOUNDS.value
    """The session would hold more outbounds than it may, the agent's included."""
    SESSION_ENDING = WorkflowChannelRefusalCode.SESSION_ENDING.value
    """The session is ending."""
    NO_CONTROL_PLANE = WorkflowChannelRefusalCode.NO_CONTROL_PLANE.value
    """The worker has no connection to the agents control plane."""
    UNAVAILABLE = WorkflowChannelRefusalCode.UNAVAILABLE.value
    """The control plane could not set up the inbound, or the outbound's card, in time."""
    UNSUPPORTED = WorkflowChannelRefusalCode.UNSUPPORTED.value
    """Not supported yet: the control plane is too old for session-level inbounds or outbounds, or this SDK does not
    run what was asked, such as outbounds."""
    NOT_IN_SESSION = "not_in_session"
    """Called outside a session's tool or hook, or on a runtime that does not send a session's inbound or outbound
    calls."""


_MESSAGES: dict[str, str] = {
    ChannelErrorCode.CHANNELS_DISABLED: "Session-level inbounds are not enabled for this workspace.",
    ChannelErrorCode.CHILD_SESSION: "Only a root session can add inbounds, not a subagent's session.",
    ChannelErrorCode.SHARED_WORKER: (
        "This agent is deployed without code of its own: only an agent deployed with its code can add inbounds."
    ),
    ChannelErrorCode.BUILTIN_AGENT: "A built-in agent cannot add inbounds.",
    ChannelErrorCode.USER_IDENTITY: (
        "This agent acts as the session's user, so it cannot add inbounds: an event would prompt it with that "
        "user's credentials. Use run_as='deployment' connectors."
    ),
    ChannelErrorCode.ENCRYPTED_SESSION: (
        "This session's content is encrypted, and an inbound's events would not be: an encrypted session cannot add "
        "inbounds."
    ),
    ChannelErrorCode.NO_TRIGGER_CREATOR: (
        "This agent was served or deployed with a workspace API key, so it cannot add inbounds: serve or deploy it "
        "with a user API key."
    ),
    ChannelErrorCode.WEBHOOK_UNUSABLE: (
        "The inbound's webhook is not a workspace-owned webhook of the agent's workspace: use one of those."
    ),
    ChannelErrorCode.SESSION_CAP: "This session has as many inbounds as it may: remove one before adding another.",
    ChannelErrorCode.AGENT_CAP: (
        "This agent's sessions have as many inbounds as they may: remove one, or end a session, before adding another."
    ),
    ChannelErrorCode.RATE_LIMITED: "This session changed its inbounds too often: try again in a minute.",
    ChannelErrorCode.SESSION_ENDED: "The session has ended.",
    ChannelErrorCode.WORKER_UNSUPPORTED: (
        "The agent's worker runs an SDK too old for session-level inbounds: deploy it with a newer SDK."
    ),
    ChannelErrorCode.TOO_LARGE: "The inbound is too large: give it fewer or shorter fields.",
    ChannelErrorCode.NON_DEFAULT_VERSION: (
        "This session runs a non-default version of its agent, and inbounds belong to the version its name resolves "
        "to: add the inbound from a session of the default version."
    ),
    ChannelErrorCode.ROUTE_TAKEN: (
        "Another session, or another callback, holds an open card with this key: give each callback's card its own key."
    ),
    ChannelErrorCode.UNKNOWN_CLASS: (
        "The inbound's class is not one the agent's worker knows: define it at module level, with a type, in a "
        "module the agent's code imports."
    ),
    ChannelErrorCode.INVALID_MATCH: (
        "The inbound's subscription match is not a jmespath expression that parses: quote values with "
        "channels.literal(...)."
    ),
    ChannelErrorCode.RULE_NOT_SESSION: (
        "A session's own inbound takes session=channels.this_session(): declare an inbound that starts sessions "
        "in Agent(channels=...)."
    ),
    ChannelErrorCode.ID_CONFLICT: (
        "The session has another inbound with this ID: remove it first, or give this one another id=."
    ),
    ChannelErrorCode.DECLARED_ID: (
        "The agent declares an inbound with this ID, or one with this ID started the session: "
        "give this one another id=."
    ),
    ChannelErrorCode.TOO_MANY_OUTBOUNDS: (
        f"A session holds at most {SESSION_OUTBOUNDS_MAX} outbounds, the agent's included: remove one before adding "
        "another."
    ),
    ChannelErrorCode.SESSION_ENDING: "The session is ending: it takes no new inbound.",
    ChannelErrorCode.NO_CONTROL_PLANE: (
        "This worker has no connection to the agents control plane: run the agent with agents serve or agents deploy."
    ),
    ChannelErrorCode.UNAVAILABLE: "The inbound could not be set up in time, and was not added: try again later.",
    ChannelErrorCode.UNSUPPORTED: "The agents control plane is too old for session-level inbounds.",
    ChannelErrorCode.NOT_IN_SESSION: (
        "Session-level inbounds are not available here: ctx.session.channels works only in a session's tool or hook, "
        "while the call runs, on a runtime that supports them."
    ),
}


# The messages of the codes an outbound call shares with the inbound ones, in its own words: every code whose message
# in _MESSAGES speaks of inbounds, and an outbound can get.
_OUTBOUND_MESSAGES: dict[str, str] = {
    ChannelErrorCode.CHANNELS_DISABLED: "Session-level outbounds are not enabled for this workspace.",
    ChannelErrorCode.CHILD_SESSION: "Only a root session can change its outbounds, not a subagent's session.",
    ChannelErrorCode.SHARED_WORKER: (
        "This agent is deployed without code of its own: only an agent deployed with its code can have outbounds."
    ),
    ChannelErrorCode.BUILTIN_AGENT: "A built-in agent cannot have outbounds.",
    ChannelErrorCode.USER_IDENTITY: (
        "This agent acts as the session's user, so it cannot add an interactive outbound: anyone who sees its cards "
        "could approve a tool that runs with that user's credentials. Add one without interactive, or use "
        "run_as='deployment' connectors."
    ),
    ChannelErrorCode.ENCRYPTED_SESSION: (
        "This session's content is encrypted, and what an outbound posts would not be: an encrypted session cannot "
        "add outbounds."
    ),
    ChannelErrorCode.WEBHOOK_UNUSABLE: (
        "The outbound's webhook is not a workspace-owned webhook of the agent's workspace: use one of those."
    ),
    ChannelErrorCode.RATE_LIMITED: "This session changed its outbounds too often: try again in a minute.",
    ChannelErrorCode.WORKER_UNSUPPORTED: (
        "The agent's worker runs an SDK too old for session-level outbounds: deploy it with a newer SDK."
    ),
    ChannelErrorCode.INVALID_MATCH: (
        "The outbound's interactive match or key is not a jmespath expression that parses: quote values with "
        "channels.literal(...)."
    ),
    ChannelErrorCode.UNAVAILABLE: "The outbound's card could not be recorded in time: try again later.",
    ChannelErrorCode.UNSUPPORTED: "The agents control plane is too old for session-level outbounds.",
    ChannelErrorCode.TOO_LARGE: "The outbound is too large: give it fewer or shorter fields.",
    ChannelErrorCode.UNKNOWN_CLASS: (
        "The outbound's class is not one the agent's worker knows: define it at module level, with a type, in a "
        "module the agent's code imports."
    ),
    ChannelErrorCode.ID_CONFLICT: (
        "The session has another outbound with this ID: remove it first, or give this one another id=."
    ),
    ChannelErrorCode.DECLARED_ID: "The agent declares an outbound with this ID: give this one another id=.",
    ChannelErrorCode.SESSION_ENDING: "The session is ending: it takes no new outbound.",
    ChannelErrorCode.NOT_IN_SESSION: (
        "Session-level outbounds are not available here: ctx.session.channels.outbounds works only in a tool or hook "
        "of its own session, while the call runs, on a runtime that supports them."
    ),
}


class ChannelError(AgentsError, ToolError):
    """A session could not add, list, remove or replace one of its inbounds or outbounds, or start with them.

    The SDK raises one of its two kinds: ``InboundError`` about inbounds, ``OutboundError`` about outbounds. Catch
    ``ChannelError`` for both.

    Raised in a tool, it is a ``ToolError``: the model reads its message, which says what to do, whatever
    ``Agent(tool_errors=...)`` says.
    """

    def __init__(self, code: str, message: str | None = None, *, inbound_id: str | None = None) -> None:
        """
        Args:
            code: Why, a ``ChannelErrorCode`` value, or a code a newer control plane sent.
            message: What went wrong and what to do. Defaults to the code's own message.
            inbound_id: The ID of the inbound it is about, when there is one.
        """
        super().__init__(message or self._default_message(str(code)))
        self.code = str(code)
        """Why: a ``ChannelErrorCode`` value, kept as a ``str`` so that a newer code is kept as is."""
        self.inbound_id = inbound_id
        """The ID of the inbound it is about, or None."""

    @staticmethod
    def _default_message(code: str) -> str:
        return _MESSAGES.get(code) or f"The inbound was refused ({code})."


class InboundError(ChannelError):
    """A session could not add, list or remove one of its inbounds, or start with them."""


class OutboundError(ChannelError):
    """A session could not add, list, remove or replace its outbounds, or an agent could not declare them."""

    def __init__(self, code: str, message: str | None = None, *, outbound_id: str | None = None) -> None:
        """
        Args:
            code: Why, a ``ChannelErrorCode`` value, or a code a newer control plane sent.
            message: What went wrong and what to do. Defaults to the code's own message, about outbounds.
            outbound_id: The ID of the outbound it is about, when there is one.
        """
        super().__init__(code, message)
        self.outbound_id = outbound_id
        """The ID of the outbound it is about, or None."""

    @staticmethod
    def _default_message(code: str) -> str:
        return _OUTBOUND_MESSAGES.get(code) or _MESSAGES.get(code) or f"The outbound was refused ({code})."


# The codes whose text the Workflow writes for the author, such as which part of their class failed.
_WORKFLOW_CODES = frozenset(code.value for code in WorkflowChannelRefusalCode)


def _channel_error(refused: ChannelRefusal, kind: type[InboundError] | type[OutboundError]) -> ChannelError:
    # `kind` is what the refused call was about, which the caller knows: a refusal naming no inbound or outbound, such
    # as a refused `set` or `rate_limited`, has the words of its kind. The Workflow's own codes carry text written for
    # the author; the controller's are read with the SDK's own text, but for a code this SDK has no text for, such as
    # one a newer control plane added, whose own text says what to do.
    message = refused.message if refused.code in _WORKFLOW_CODES or refused.code not in _MESSAGES else None
    if kind is OutboundError:
        return OutboundError(refused.code, message, outbound_id=refused.outbound_id)
    return InboundError(refused.code, message, inbound_id=refused.inbound_id)


__all__ = ["ChannelError", "ChannelErrorCode", "InboundError", "OutboundError"]
