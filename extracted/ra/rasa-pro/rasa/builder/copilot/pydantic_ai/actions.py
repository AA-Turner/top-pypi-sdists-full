"""Actions: clicks that reach the chat and run without the model.

A click in Studio is a chat run whose ``state.action`` names an action ``type``
and its fields. An :class:`ActionHandlers` registered with the runtime handles
some action types. The host runs the handler before the classifier and the
model, then streams a complete AG-UI run with the handler's CUSTOM events.

The handler writes the user row's text itself from the action, so no free
text from the client enters the history without moderation.
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Sequence
from http import HTTPStatus
from typing import TYPE_CHECKING, Any, Protocol

import structlog
from pydantic import BaseModel, ConfigDict, Field, field_validator

from rasa.builder.copilot.pydantic_ai import ag_ui_events
from rasa.builder.copilot.pydantic_ai.custom_events import (
    is_custom_event,
    persisted_custom_event_row,
)
from rasa.builder.copilot.pydantic_ai.persisted_messages import user_row
from rasa.builder.copilot.pydantic_ai.types import RunRequest

if TYPE_CHECKING:
    from rasa.builder.copilot.pydantic_ai.run_context import CopilotRunContext
    from rasa.builder.copilot.pydantic_ai.thread_store import ThreadStore

structlogger = structlog.get_logger()

UNKNOWN_ACTION_CODE = "unknown_action"


class ActionResult(BaseModel):
    """What a handled action adds to the chat.

    ``user_text`` is the user row's text. ``events`` are the CUSTOM events to
    stream, each also saved as a custom event row.
    """

    model_config = ConfigDict(frozen=True)

    user_text: str
    events: list[dict[str, Any]] = Field(default_factory=list)

    @field_validator("events")
    @classmethod
    def _events_are_custom(cls, events: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not all(is_custom_event(event) for event in events):
            raise ValueError("An action streams only CUSTOM events.")
        return events


class ActionRefused(Exception):
    """A handler refuses the action; the host answers ``status`` with ``code``.

    The default 409 fits an action that the current state refuses. Use 400 for
    a malformed action and 404 for an unknown target.
    """

    def __init__(
        self, code: str, message: str, status: HTTPStatus = HTTPStatus.CONFLICT
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status


class ActionHandlers(Protocol):
    """Handles click actions. A handler runs with no agent run."""

    def action_types(self) -> list[str]:
        """Return the action types this handler handles."""
        ...

    async def handle_action(
        self, action: dict[str, Any], deps: CopilotRunContext
    ) -> ActionResult:
        """Handle one action, or raise :class:`ActionRefused`."""
        ...


def action_handlers_of(
    action_handlers: Sequence[ActionHandlers],
) -> dict[str, ActionHandlers]:
    """Map each action type to the handler that handles it.

    Raises:
        ValueError: Two handlers handle the same action type.
    """
    handlers: dict[str, ActionHandlers] = {}
    for handler in action_handlers:
        for action_type in handler.action_types():
            if action_type in handlers:
                raise ValueError(f"Two handlers handle the action {action_type}.")
            handlers[action_type] = handler
    return handlers


def action_rows(result: ActionResult, run_id: str) -> list[dict[str, Any]]:
    """Build the thread rows for a handled action, in stream order."""
    return [
        user_row(result.user_text),
        *(
            persisted_custom_event_row(event, f"{event['name']}-{run_id}-{index}")
            for index, event in enumerate(result.events)
        ),
    ]


async def stream_action_run(
    result: ActionResult,
    run_request: RunRequest,
    *,
    thread_store: ThreadStore | None,
    timeout: float,
) -> AsyncIterator[dict[str, Any]]:
    """Save a handled action's rows, then stream its complete AG-UI run.

    The rows are saved first and best-effort, as for a refused chat run, so a
    reload shows the action even when the client disconnects mid-stream.
    """
    if thread_store is not None:
        await _persist_action(thread_store, result, run_request, timeout)
    yield ag_ui_events.run_started(run_request.thread_id, run_request.run_id)
    for event in result.events:
        yield event
    yield ag_ui_events.run_finished(run_request.thread_id, run_request.run_id)


async def _persist_action(
    thread_store: ThreadStore,
    result: ActionResult,
    run_request: RunRequest,
    timeout: float,
) -> None:
    try:
        async with asyncio.timeout(timeout):
            await thread_store.append_messages(
                run_request.thread_id, action_rows(result, run_request.run_id)
            )
    except Exception as exc:
        structlogger.warning(
            "copilot_v2.action.persist_failed",
            thread_id=run_request.thread_id,
            error_type=type(exc).__name__,
        )
