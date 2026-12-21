"""Session notices: what a Session tells its user beside the conversation.

Each notice goes out as a notice event on every open and refresh, and into
public history once, keyed by its identity in `shown_notices`. The notices are
capability source failures, the host's completion profile warnings, the
warning that a model without image input gets `[Image]` in place of images,
the notice that a stop holds input that would start a Turn on its own, and the
errors and warnings a Session restored on other code shows once
(`append_error_notices_once`, `append_warning_notices_once`).
"""

from collections.abc import Mapping, Sequence
from typing import Literal

from pydantic import JsonValue, TypeAdapter

from ...app_server.session import NoticeEvent, SessionEvent
from ...core import protocol as core_protocol
from ...core._native import HarnessSession
from ...session_values import ForkedContext, SubagentContext
from ..capabilities.models import (
    DECLARED_TOOLS_NOT_FOUND,
    TOOL_SCHEMA_NOT_OBJECT,
    CapabilitySourceNotice,
    ConnectorAllSelection,
    FailedMistralConnectorSourceSnapshot,
    McpSourceSnapshot,
    MistralConnectorSourceSnapshot,
    SessionMaterialization,
)
from ..capabilities.plugins.mistral_connectors import (
    MISTRAL_CONNECTORS_SOURCE_ID,
    connector_snapshot,
)
from ..completion.profile import IMAGES_REPLACED, CompletionWarning
from ..content import is_image_media_type
from .commands import ContextMessage
from .continuation import NOTICE_KEY_ANNOTATION
from .events.production import append_event_batch, build_session_notice_event
from .state import RuntimeSessionState

_SUBAGENT_CONTEXT: TypeAdapter[SubagentContext] = TypeAdapter(SubagentContext)

_CAPABILITY_NOTICE_PREFIX = "capability:"
_HTTP_CREDENTIAL_CONTEXT_PREFIX = "http_credential:"
_CONNECTOR_SOURCE_PREFIX = f"{MISTRAL_CONNECTORS_SOURCE_ID}:"

CONNECTOR_CONTEXT_MAX_CHARS = 1000
"""The longest connector message the model gets with one input when all connectors are selected.

A catalog can fail or recover many connectors in one listing. Past this, the message counts the
connectors it leaves out instead of listing them; that count is part of the bound. About 7
connector sentences fit.
"""


def capability_context_to_deliver(state: RuntimeSessionState) -> dict[str, ContextMessage]:
    """The pending capability context messages, as the next input gives them to the model.

    By source id. When all connectors are selected, the connector messages are one message under
    the catalog's source id, bounded by `CONNECTOR_CONTEXT_MAX_CHARS`: the developer still gets
    one notice per connector, but the model gets no wall of text from a large catalog.
    """

    pending = {
        **state.pending_capability_context_messages,
        **_http_credential_recovery_context(state),
        **{
            source_id: message
            for source_id, message in _http_credential_context(state).items()
            if f"{_HTTP_CREDENTIAL_CONTEXT_PREFIX}{_context_text(message)}"
            not in state.shown_notices
        },
    }
    connector_snapshot = _active_connector_snapshot(state)
    if connector_snapshot is None or not isinstance(
        connector_snapshot.configuration.selection, ConnectorAllSelection
    ):
        return dict(pending)
    connector_ids = [
        source_id for source_id in pending if source_id.startswith(_CONNECTOR_SOURCE_PREFIX)
    ]
    if not connector_ids:
        return dict(pending)
    healthy = (
        connector_snapshot.recovery_context()
        if isinstance(connector_snapshot, MistralConnectorSourceSnapshot)
        else {}
    )
    # A connector that cannot be used matters more to the model than one that came back.
    failed = [source_id for source_id in connector_ids if source_id not in healthy]
    recovered = [source_id for source_id in connector_ids if source_id not in failed]
    catalog = pending.get(MISTRAL_CONNECTORS_SOURCE_ID)
    catalog_text = _context_text(catalog) if catalog is not None else None
    connector_texts = [_context_text(pending[source_id]) for source_id in [*failed, *recovered]]
    shown = len(connector_texts)
    text = _connector_text(catalog_text, connector_texts, len(failed), shown)
    while len(text) > CONNECTOR_CONTEXT_MAX_CHARS and shown > 0:
        shown -= 1
        text = _connector_text(catalog_text, connector_texts, len(failed), shown)
    combined = ContextMessage(content=[core_protocol.TextContentBlock(text=text)])
    delivered: dict[str, ContextMessage] = {}
    for source_id, message in pending.items():
        if source_id == MISTRAL_CONNECTORS_SOURCE_ID or source_id.startswith(
            _CONNECTOR_SOURCE_PREFIX
        ):
            delivered.setdefault(MISTRAL_CONNECTORS_SOURCE_ID, combined)
        else:
            delivered[source_id] = message
    return delivered


def _http_credential_context(state: RuntimeSessionState) -> dict[str, ContextMessage]:
    snapshot = _active_connector_snapshot(state)
    if not isinstance(snapshot, MistralConnectorSourceSnapshot):
        return {}

    return {
        source_id: ContextMessage(content=[core_protocol.TextContentBlock(text=text)])
        for source_id, text in snapshot.http_credential_identities().items()
    }


def _http_credential_recovery_context(state: RuntimeSessionState) -> dict[str, ContextMessage]:
    snapshot = _active_connector_snapshot(state)
    if not isinstance(snapshot, MistralConnectorSourceSnapshot):
        return {}

    healthy = _healthy_sources(
        state.capability_materializations.get(state.active_capability_revision)
    )
    return {
        source_id: ContextMessage(content=[core_protocol.TextContentBlock(text=text)])
        for source_id, text in snapshot.http_credential_recoveries(healthy).items()
        if _capability_notice_shown(state, source_id)
    }


def requeue_capability_notices(
    state: RuntimeSessionState, kept_texts: Mapping[str, str | None]
) -> None:
    """Queue again, for the next Turn, what the model must hear about each source whose
    delivery a rewind removed, by `kept_texts`: the source's last message the rewind keeps, or
    None when it keeps none.

    A source still failing gives its current notice, a recovered one the text that tells its
    recovery, and an HTTP credential its current identity, each unless the kept message already
    says it; a recovery is told only when a kept message told the failure. A source no longer
    configured gives nothing. The catalog's source id stands for every connector, whose notices
    it delivers as one message. A message already waiting stays as it is.
    """

    materialization = state.capability_materializations.get(state.active_capability_revision)
    notices = materialization.source_notices if materialization is not None else []
    current = {notice.source_id: notice.context_message for notice in notices}
    healthy = _healthy_sources(materialization)
    identities = {
        source_id: _context_text(message)
        for source_id, message in _http_credential_context(state).items()
    }
    requeued: dict[str, str] = {}
    for source_id, kept in kept_texts.items():
        if source_id == MISTRAL_CONNECTORS_SOURCE_ID:
            requeued.update(
                _requeued_connector_messages(current, healthy, kept, _connector_names(state))
            )
        elif source_id in current:
            requeued[source_id] = current[source_id]
        elif source_id in identities:
            requeued[source_id] = identities[source_id]
        elif source_id in healthy and kept is not None:
            requeued[source_id] = healthy[source_id]
    for source_id, text in requeued.items():
        if text == kept_texts.get(source_id):
            continue
        state.pending_capability_context_messages.setdefault(
            source_id, ContextMessage(content=[core_protocol.TextContentBlock(text=text)])
        )


def _requeued_connector_messages(
    current: Mapping[str, str],
    healthy: Mapping[str, str],
    kept: str | None,
    names: Mapping[str, str],
) -> dict[str, str]:
    """The connector messages to queue again after a rewind removed the catalog's message, which
    delivers every connector's as one: each failing connector's notice, and the recovery of each
    healthy connector that the kept catalog message names, since every failure notice names its
    connector and a connector that never failed must not be told it came back. The catalog's own
    recovery is not told: no kept text says the catalog failed. A text the kept catalog message
    already holds is left out."""
    connectors = {
        **{
            source_id: text
            for source_id, text in healthy.items()
            if kept is not None and source_id in names and _names_connector(kept, names[source_id])
        },
        **{source_id: text for source_id, text in current.items() if _is_connector(source_id)},
    }
    return {
        source_id: text
        for source_id, text in connectors.items()
        if kept is None or text not in kept
    }


def _connector_names(state: RuntimeSessionState) -> dict[str, str]:
    snapshot = _active_connector_snapshot(state)
    if not isinstance(snapshot, MistralConnectorSourceSnapshot):
        return {}
    return {
        f"{_CONNECTOR_SOURCE_PREFIX}{connector.id}": connector.name
        for connector in snapshot.connectors
    }


def _names_connector(text: str, name: str) -> bool:
    return f"Connector {name!r}" in text or f"connector {name!r}" in text


def _is_connector(source_id: str) -> bool:
    return source_id == MISTRAL_CONNECTORS_SOURCE_ID or source_id.startswith(
        _CONNECTOR_SOURCE_PREFIX
    )


def record_capability_context_delivered(state: RuntimeSessionState) -> None:
    # Identity is derived at intake, not queued work: an idle Session can checkpoint
    # before its first Turn. Only a committed delivery marks the current identity shown.
    for message in _http_credential_context(state).values():
        key = f"{_HTTP_CREDENTIAL_CONTEXT_PREFIX}{_context_text(message)}"
        if key not in state.shown_notices:
            state.shown_notices.append(key)

    recovery_keys = {
        _CAPABILITY_NOTICE_PREFIX + source_id
        for source_id in _http_credential_recovery_context(state)
    }
    state.shown_notices = [
        key for key in state.shown_notices if key.rsplit("#", 1)[0] not in recovery_keys
    ]
    state.pending_capability_context_messages.clear()


def _connector_text(
    catalog_text: str | None, connector_texts: list[str], failed_count: int, shown: int
) -> str:
    """The connector message with its first `shown` connector texts, counting the others.

    `connector_texts` lists the failed connectors' texts first, then the recovered ones'.
    """

    texts = [catalog_text] if catalog_text is not None else []
    texts += connector_texts[:shown]
    hidden_failed = max(failed_count - shown, 0)
    hidden_recovered = len(connector_texts) - max(shown, failed_count)
    if hidden_failed:
        texts.append(f"{_left_out(hidden_failed, texts)} cannot be used now.")
    if hidden_recovered:
        verb = "is" if hidden_recovered == 1 else "are"
        texts.append(f"{_left_out(hidden_recovered, texts)} {verb} available again.")
    return " ".join(texts)


def _left_out(count: int, texts: list[str]) -> str:
    """The subject of a sentence about connectors left out of the listed ones."""

    noun = "connector" if count == 1 else "connectors"
    return f"And {count} other {noun}" if texts else f"{count} {noun}"


def _active_connector_snapshot(
    state: RuntimeSessionState,
) -> MistralConnectorSourceSnapshot | FailedMistralConnectorSourceSnapshot | None:
    materialization = state.capability_materializations.get(state.active_capability_revision)
    if materialization is None:
        return None
    return connector_snapshot(materialization)


def _context_text(message: ContextMessage) -> str:
    return " ".join(
        block.text for block in message.content if isinstance(block, core_protocol.TextContentBlock)
    )


def replace_capability_notices(
    state: RuntimeSessionState,
    materialization: SessionMaterialization | None,
    *,
    emitted_at: int,
) -> None:
    notices = materialization.source_notices if materialization is not None else []
    healthy = _healthy_sources(materialization)
    state.shown_notices = [_with_connector_status(key) for key in state.shown_notices]
    current = {_capability_notice_key(notice) for notice in notices}
    http_recoveries = _http_credential_recovery_context(state)
    # A source listed now whose failure notice was shown before has recovered; the
    # model saw it reported unavailable, so it is told the tools are back. A listed source
    # can keep a notice of its own, for the tools left out of it: that one is not a failure.
    recovered = {
        source_id: text
        for source_id, text in healthy.items()
        if _capability_notice_shown(state, source_id)
        and source_id not in http_recoveries
        and not any(
            notice.source_id == source_id and _capability_notice_key(notice) in state.shown_notices
            for notice in notices
        )
    }
    state.pending_capability_context_messages = {
        # An undelivered message about a source that is still listed is that source's
        # recovery: a later refresh keeps it until a Turn delivers it.
        **{
            source_id: message
            for source_id, message in state.pending_capability_context_messages.items()
            if source_id in healthy and source_id not in http_recoveries
        },
        **{
            source_id: ContextMessage(content=[core_protocol.TextContentBlock(text=text)])
            for source_id, text in recovered.items()
        },
        # A notice already shown was told to the model, unless its message still waits for a
        # Turn: a re-install does not tell it again.
        **{
            notice.source_id: ContextMessage(
                content=[
                    core_protocol.TextContentBlock(
                        text=" ".join(
                            text
                            for text in (recovered.get(notice.source_id), notice.context_message)
                            if text is not None
                        )
                    )
                ]
            )
            for notice in notices
            if _capability_notice_key(notice) not in state.shown_notices
            or notice.source_id in state.pending_capability_context_messages
        },
    }
    http_identity_keys = {
        f"{_HTTP_CREDENTIAL_CONTEXT_PREFIX}{_context_text(message)}"
        for message in _http_credential_context(state).values()
    }
    state.shown_notices = [
        key
        for key in state.shown_notices
        if not key.startswith(_HTTP_CREDENTIAL_CONTEXT_PREFIX) or key in http_identity_keys
    ]

    # HTTP recovery is observational context, not unfinished work. Retain its
    # current shown-failure fact until intake delivers it, without blocking idle.
    http_recovery_keys = {_CAPABILITY_NOTICE_PREFIX + source_id for source_id in http_recoveries}
    # A source that recovers and fails again, or changes state, is shown again.
    state.shown_notices = [
        key
        for key in state.shown_notices
        if not key.startswith(_CAPABILITY_NOTICE_PREFIX)
        or key in current
        or key.rsplit("#", 1)[0] in http_recovery_keys
    ]
    _publish_session_notices(
        state,
        [
            (
                _capability_notice_key(notice),
                notice.public_message,
                _capability_notice_details(notice),
            )
            for notice in notices
        ],
        emitted_at=emitted_at,
    )


def _capability_notice_key(notice: CapabilitySourceNotice) -> str:
    """The identity of a shown notice: its source, and a connector's state or an MCP source's
    failure reason when it has one.

    A connector can go from unavailable to not signed in, and an MCP server from unreachable to
    rejecting the credential; the new state is a new notice. A notice for the tools left out of
    a listed source names them, so other tools left out make a new notice too.
    """
    key = _CAPABILITY_NOTICE_PREFIX + notice.source_id
    if notice.connector is not None:
        return f"{key}#{notice.connector.status}"
    if notice.reason in (TOOL_SCHEMA_NOT_OBJECT, DECLARED_TOOLS_NOT_FOUND):
        return f"{key}#{notice.reason}#{notice.public_message}"
    return key if notice.reason is None else f"{key}#{notice.reason}"


def _with_connector_status(key: str) -> str:
    """A saved notice key, with `#unsupported` added to a connector key saved without a status.

    Keys saved before they had a status were all for unsupported connectors, the only connector
    notice then.
    """
    connector_prefix = f"{_CAPABILITY_NOTICE_PREFIX}{MISTRAL_CONNECTORS_SOURCE_ID}:"
    if key.startswith(connector_prefix) and "#" not in key:
        return f"{key}#unsupported"
    return key


def _capability_notice_shown(state: RuntimeSessionState, source_id: str) -> bool:
    key = _CAPABILITY_NOTICE_PREFIX + source_id
    return any(shown == key or shown.startswith(f"{key}#") for shown in state.shown_notices)


def _healthy_sources(materialization: SessionMaterialization | None) -> dict[str, str]:
    """The sources whose tools are installed, each with the text that tells their recovery."""

    healthy: dict[str, str] = {}
    for snapshot in materialization.source_snapshots if materialization is not None else []:
        if isinstance(snapshot, McpSourceSnapshot):
            healthy[snapshot.source.id] = f"{snapshot.source.name} tools are available again."
        elif isinstance(snapshot, MistralConnectorSourceSnapshot):
            healthy.update(snapshot.recovery_context())
    return healthy


def _capability_notice_details(notice: CapabilitySourceNotice) -> JsonValue:
    if notice.connector is not None:
        return {
            "source_id": notice.source_id,
            **notice.connector.model_dump(mode="json", exclude_none=True),
        }
    if notice.reason is not None:
        return {"source_id": notice.source_id, "reason": notice.reason}
    return {"source_id": notice.source_id}


def append_completion_warning_notices(
    state: RuntimeSessionState,
    warnings: tuple[CompletionWarning, ...],
    *,
    emitted_at: int,
) -> None:
    """Show the host's completion profile warnings to clients in Session history."""
    _publish_session_notices(
        state,
        [
            (
                f"completion:{warning.code.value}:{warning.subject}",
                warning.message,
                {"code": warning.code.value, "subject": warning.subject},
            )
            for warning in warnings
        ],
        emitted_at=emitted_at,
    )


def append_error_notices_once(
    state: RuntimeSessionState,
    notices: Sequence[tuple[str, str, JsonValue]],
    *,
    emitted_at: int,
) -> None:
    """Show each error notice, by key, the first time only: a later open shows it no more."""
    _publish_session_notices(
        state,
        [notice for notice in notices if notice[0] not in state.shown_notices],
        emitted_at=emitted_at,
        level="error",
    )


def append_warning_notices_once(
    state: RuntimeSessionState,
    notices: Sequence[tuple[str, str, JsonValue]],
    *,
    emitted_at: int,
) -> None:
    """Show each warning notice, by key, the first time only: a later open shows it no more."""
    _publish_session_notices(
        state,
        [notice for notice in notices if notice[0] not in state.shown_notices],
        emitted_at=emitted_at,
        level="warning",
    )


def warn_when_history_images_are_replaced(
    state: RuntimeSessionState, core: HarnessSession, *, emitted_at: int
) -> None:
    """Warn on open or refresh when a model without image input meets images in its context."""
    if state.config.settings.context.model_facts.accepts_images():
        return
    conversation = core_protocol.ConversationSeed.model_validate_json(
        core.export_conversation(
            _SUBAGENT_CONTEXT.dump_json(ForkedContext(mode="forked", turns="all")).decode()
        )
    )
    if any(
        holds_images(entry.message.content)
        for entry in conversation.messages
        if isinstance(entry.message, core_protocol.UserMessage | core_protocol.ToolMessage)
    ):
        warn_when_images_are_replaced(state, emitted_at=emitted_at)


def warn_when_images_are_replaced(state: RuntimeSessionState, *, emitted_at: int) -> None:
    """Tell the user that a model without image input gets `[Image]` in place of images."""
    if not state.config.settings.context.model_facts.accepts_images():
        append_completion_warning_notices(state, (IMAGES_REPLACED,), emitted_at=emitted_at)


def holds_images(content: list[core_protocol.ContentBlock]) -> bool:
    """Whether content has an image block or an embedded resource that holds an image.

    The media type is read by `is_image_media_type`: Core's `embedded_image` rule.
    """
    return any(
        isinstance(block, core_protocol.ImageContentBlock)
        or (
            isinstance(block, core_protocol.EmbeddedResourceContentBlock)
            and isinstance(block.resource, core_protocol.BlobResourceContents)
            and is_image_media_type(block.resource.mime_type)
        )
        for block in content
    )


IDLE_START_HELD_NOTICE = "idle_start:held"
"""The key of the notice that a stop holds input that would start a Turn on its own. A
controller's next Turn removes it, so the next hold can show it again."""


def notice_held_idle_start(state: RuntimeSessionState, *, emitted_at: int) -> None:
    """Tell the user that input that would start this idle agent's Turn waits, once per hold.

    Under `SubagentPolicy.hold_after_stop`, after a stop. The notice is for readers only:
    the model never sees it.
    """
    if IDLE_START_HELD_NOTICE in state.shown_notices:
        return
    _publish_session_notices(
        state,
        [
            (
                IDLE_START_HELD_NOTICE,
                "Input arrived after the agent was stopped. It reads it with the next message.",
                {"code": "idle_start_held"},
            )
        ],
        emitted_at=emitted_at,
    )


IDLE_START_BUDGET_NOTICE = "idle_start:budget"
"""The key of the notice that input that would start a Turn on its own waits, because the agent
has started as many as the operator allows. A controller's next input, or another automatic Turn
starting under a raised budget, removes it, so the next spent budget can show it again."""


def notice_idle_start_budget(state: RuntimeSessionState, *, emitted_at: int) -> None:
    """Tell the user that input that would start this idle agent's Turn waits, once per spent
    budget.

    The agent has started `max_automatic_turns` Turns on its own since its controller's last
    input. The notice is for readers only: the model never sees it.
    """
    if IDLE_START_BUDGET_NOTICE in state.shown_notices:
        return
    count = state.idle_starts.automatic_turns
    noun = "turn" if count == 1 else "turns"
    _publish_session_notices(
        state,
        [
            (
                IDLE_START_BUDGET_NOTICE,
                f"The agent started {count} {noun} on its own since "
                "the user's or its parent agent's last message. Input from its subagents and "
                "background processes now waits for the next one.",
                {"code": "idle_start_budget_reached"},
            )
        ],
        emitted_at=emitted_at,
    )


def _publish_session_notices(
    state: RuntimeSessionState,
    notices: list[tuple[str, str, JsonValue]],
    *,
    emitted_at: int,
    level: Literal["warning", "error"] = "warning",
) -> None:
    """Publish each notice as a notice event, and add those not already shown to public history.

    The event goes out on every open and refresh, as it always has; the history
    entry is what a reader sees in the snapshot. Its annotations carry the notice's key
    as `notice_key`, which `SessionContinuation.from_history` reads.
    """
    events: list[SessionEvent] = [
        NoticeEvent(message=message, details=details) for _key, message, details in notices
    ]
    for key, message, details in notices:
        if key in state.shown_notices:
            continue
        state.shown_notices.append(key)
        events.append(
            build_session_notice_event(
                state,
                message=message,
                details=details,
                annotations={NOTICE_KEY_ANNOTATION: key},
                emitted_at=emitted_at,
                level=level,
            )
        )
    if not events:
        return
    append_event_batch(state, events, emitted_at=emitted_at)


__all__ = [
    "IDLE_START_BUDGET_NOTICE",
    "IDLE_START_HELD_NOTICE",
    "append_completion_warning_notices",
    "append_error_notices_once",
    "append_warning_notices_once",
    "holds_images",
    "notice_held_idle_start",
    "notice_idle_start_budget",
    "replace_capability_notices",
    "warn_when_history_images_are_replaced",
    "warn_when_images_are_replaced",
]
