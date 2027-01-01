from __future__ import annotations

import copy
import json
from collections.abc import AsyncGenerator
from contextlib import AbstractAsyncContextManager, aclosing, nullcontext
from typing import TYPE_CHECKING, Any

import structlog
from pydantic import ValidationError

from rasa.builder.copilot.deployment import CopilotDeployer, copilot_lease_holder
from rasa.builder.copilot.lease_renewal import LeaseRenewer
from rasa.builder.copilot.models import EventContent
from rasa.builder.copilot.pydantic_ai import ag_ui_events
from rasa.builder.copilot.pydantic_ai.hooks import build_commit_hook
from rasa.builder.copilot.pydantic_ai.model_registry import validate_model
from rasa.builder.copilot.pydantic_ai.types import (
    Message,
    ReasoningEffort,
    RunHost,
    RunRequest,
    ThinkingPref,
)
from rasa.builder.copilot.registry import current_registry

if TYPE_CHECKING:
    from rasa.builder.copilot.pydantic_ai.agent import (
        PydanticAICopilot,
        TrackerContextResolver,
    )
    from rasa.builder.copilot.pydantic_ai.run_stop import RunStop
    from rasa.builder.copilot.pydantic_ai.workspace import CopilotWorkspace
    from rasa.builder.telemetry.langfuse_integration.copilot_v2_langfuse_telemetry import (  # noqa: E501
        CopilotV2TurnTrace,
    )

structlogger = structlog.get_logger()


def encode_sse_event(event: dict[str, Any]) -> str:
    """Encode one AG-UI event as an SSE data frame (data-only lines)."""
    return f"data: {json.dumps(event, separators=(',', ':'))}\n\n"


async def stream_copilot_v2_sse(
    runtime: PydanticAICopilot,
    payload: dict[str, Any] | RunRequest,
    workspace: "CopilotWorkspace",
    *,
    host: RunHost,
    tracker_context_resolver: "TrackerContextResolver | None" = None,
    turn_trace: "CopilotV2TurnTrace | None" = None,
    run_stop: "RunStop | None" = None,
) -> AsyncGenerator[str, None]:
    """Convert an AG-UI request payload into SSE frames.

    The caller owns the transport and must close this generator when it stops
    reading. That close is what cancels the agent run behind it.

    Wires the Copilot v2 end-of-run hook (commit changed files) so the web
    layer only supplies request-scoped dependencies, not runtime behavior.

    ``payload`` is either a raw AG-UI ``RunAgentInput`` mapping or an already
    parsed ``RunRequest``. Hosts that inspect the request before the agent loop
    runs — a policy pre-flight, a router — parse it once with
    ``parse_run_request`` and pass the result straight through.

    ``workspace`` is the checkout the run commits to. ``host`` carries what the
    route resolved for the run, including that checkout's path and, when the
    client opted into branching, the workspace the run may branch from.

    ``turn_trace`` observes the turn for Langfuse. Only the events are fed to
    it here; the host owns its span, because only the host has a scope that
    ends deterministically when a client disconnects mid-stream. ``None``
    streams untraced, which is what every non-web caller does.

    ``run_stop`` is the turn's stop control, which the host signals when the
    user stops the turn; ``None`` runs it to its end.
    """
    if isinstance(payload, RunRequest):
        run_request = payload
    else:
        try:
            run_request = parse_run_request(payload)
        except (KeyError, TypeError, ValueError) as exc:
            yield encode_sse_event(
                ag_ui_events.run_error(
                    str(exc), ag_ui_events.RunErrorCode.INVALID_REQUEST
                )
            )
            return

    # The host's project path and the commit hook's checkout come from the same
    # route, so the file tools write where the hook commits.
    lease_holder = copilot_lease_holder(run_request.thread_id)
    end_of_run_hook = build_commit_hook(
        workspace,
        deployer=_copilot_deployer(host),
        lease_holder=lease_holder,
    )

    async with _keep_lease_alive(host, lease_holder):
        async with aclosing(
            runtime.stream_ag_ui_events(
                run_request,
                host,
                end_of_run_hook=end_of_run_hook,
                tracker_context_resolver=tracker_context_resolver,
                run_stop=run_stop,
            )
        ) as events:
            async for event in events:
                if turn_trace is not None:
                    turn_trace.record_event(event)
                yield encode_sse_event(event)


def _copilot_deployer(host: RunHost) -> CopilotDeployer | None:
    """Return a deployer, or None without a relay token or agent id."""
    if host.model_service is None or host.agent_id is None:
        return None
    return CopilotDeployer(host.model_service, host.agent_id)


def _keep_lease_alive(
    host: RunHost, lease_holder: str
) -> AbstractAsyncContextManager[None]:
    """Renew the session's lease for the run, if the host reaches the model service."""
    if host.model_service is None or host.agent_id is None:
        return nullcontext()
    return LeaseRenewer(host.model_service, host.agent_id, lease_holder).keep_alive()


def parse_run_request(payload: dict[str, Any]) -> RunRequest:
    """Parse an AG-UI RunAgentInput-shaped payload.

    Args:
        payload: Raw request body, snake_case or camelCase ids.

    Returns:
        The typed run request. Messages with a role the runtime doesn't drive,
        or with blank content, are dropped.

    Raises:
        KeyError: If ``thread_id``/``run_id`` is missing.
        TypeError: If ``messages`` is not a list.
        ValueError: If the requested model names an unsupported provider.
    """
    raw_messages = payload.get("messages", [])
    if not isinstance(raw_messages, list):
        raise TypeError("messages must be a list")

    messages = tuple(
        Message(role=str(msg["role"]), content=str(msg.get("content", "")))
        for msg in raw_messages
        if str(msg.get("role", "")) in {"user", "assistant", "system"}
        and str(msg.get("content", "")).strip()
    )
    raw_state = payload.get("state", {})
    state: dict[str, Any] = dict(raw_state) if isinstance(raw_state, dict) else {}

    thread_id = payload.get("thread_id", payload.get("threadId"))
    run_id = payload.get("run_id", payload.get("runId"))
    if thread_id is None:
        raise KeyError("thread_id")
    if run_id is None:
        raise KeyError("run_id")

    return RunRequest(
        thread_id=str(thread_id),
        run_id=str(run_id),
        messages=messages,
        state=state,
        model=_parse_model(state),
        thinking=_parse_thinking(state),
        session_id=_parse_session_id(state),
        attachments=_parse_attachments(state),
        plan_answers=_parse_plan_answers(state),
    )


def _parse_model(state: dict[str, Any]) -> str | None:
    """Extract and validate the requested model id from AG-UI run state.

    A known model that has left the menu, such as a pick the frontend stored
    before the menu changed, runs on the default (`None`) like a plan job does.

    Raises:
        ValueError: If the model id is not one Copilot knows.
    """
    model = state.get("model")
    if model is None:
        return None
    model_str = str(model).strip()
    if not model_str:
        return None
    registry = current_registry()
    if not registry.on_menu(model_str) and registry.entry(model_str) is not None:
        structlogger.info("copilot.model.off_menu_pick_uses_default", model=model_str)
        return None
    return validate_model(model_str)


def _parse_thinking(state: dict[str, Any]) -> ThinkingPref:
    """Extract thinking preferences from AG-UI run state."""
    raw = state.get("thinking")
    if not isinstance(raw, dict):
        return ThinkingPref()

    # Enable only on a real JSON boolean ``true``. A stringy ``"false"`` would be
    # truthy under ``bool()``, so fail closed on anything that isn't literally
    # ``True`` (the frontend sends a JSON boolean).
    enabled = raw.get("enabled") is True
    budget_raw = raw.get("budget", ThinkingPref().budget)
    try:
        budget = int(budget_raw)
    except (TypeError, ValueError):
        budget = ThinkingPref().budget

    effort_raw = str(raw.get("effort", ReasoningEffort.MEDIUM.value))
    try:
        effort = ReasoningEffort(effort_raw)
    except ValueError:
        effort = ReasoningEffort.MEDIUM
    return ThinkingPref(enabled=enabled, budget=budget, effort=effort)


def _parse_session_id(state: dict[str, Any]) -> str | None:
    """Extract the Inspector session id from AG-UI run state.

    Coerces defensively like ``_parse_model``: whitespace-only degrades to
    ``None`` immediately instead of round-tripping the tracker store.
    """
    session_id = state.get("session_id")
    if session_id is None:
        return None
    session_id_str = str(session_id).strip()
    return session_id_str or None


def _parse_plan_answers(state: dict[str, Any]) -> dict[str, Any] | None:
    """Return the questions card's answers as sent, or None when not an object."""
    raw_answers = state.get("plan_answers")
    return raw_answers if isinstance(raw_answers, dict) else None


def _parse_attachments(state: dict[str, Any]) -> tuple[EventContent, ...]:
    """Extract tracker-event attachments from AG-UI run state.

    Each entry is the exact ``{type: "event", ...rawEvent}`` object v1 puts in
    ``message.content``. Malformed entries are dropped individually with a
    warning — a bad attachment must never abort the run. An unhandled
    ``ValidationError`` (a ``ValueError`` subclass) would turn the whole run
    into RUN_ERROR, and a non-dict raises ``AttributeError``, which escapes
    the caller's catch tuple entirely.
    """
    raw_attachments = state.get("attachments")
    if not isinstance(raw_attachments, list):
        return ()

    attachments: list[EventContent] = []
    dropped_count = 0
    for raw_attachment in raw_attachments:
        try:
            # EventContent's before-validator mutates its input in place;
            # deep-copy so the dicts still referenced by RunRequest.state
            # stay intact.
            attachments.append(
                EventContent.model_validate(copy.deepcopy(raw_attachment))
            )
        except (ValidationError, AttributeError, TypeError):
            dropped_count += 1
    if dropped_count:
        structlogger.warning(
            "copilot_v2.parse_attachments.dropped_malformed_entries",
            dropped_count=dropped_count,
            attachment_count=len(raw_attachments),
        )
    return tuple(attachments)
