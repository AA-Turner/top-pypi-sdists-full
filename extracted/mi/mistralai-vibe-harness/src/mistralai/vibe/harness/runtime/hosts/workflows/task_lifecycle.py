"""Build and publish Workflow custom-task lifecycle events for the Harness host."""

import asyncio
from collections.abc import Sequence

from mistralai.workflows.core._events.event_context import EventContext
from mistralai.workflows.core._events.event_utils import create_base_event_fields
from mistralai.workflows.core._events.json_patch import make_json_patch
from mistralai.workflows.protocol.v1.events import (
    CustomTaskCompleted,
    CustomTaskCompletedAttributes,
    CustomTaskFailed,
    CustomTaskFailedAttributes,
    CustomTaskInProgress,
    CustomTaskInProgressAttributes,
    CustomTaskStarted,
    CustomTaskStartedAttributes,
    Failure,
    JSONPatchPayload,
    JSONPayload,
    WorkflowEvent,
)

from ...logging import get_logger

logger = get_logger(__name__)


def require_task_lifecycle_event_context() -> EventContext:
    context = EventContext.get_singleton()
    if context is None:
        raise RuntimeError("Workflow event context is unavailable")
    return context


def build_task_started_event(
    *,
    task_id: str,
    task_type: str,
    state: object,
) -> CustomTaskStarted:
    return CustomTaskStarted(
        **create_base_event_fields(),
        attributes=CustomTaskStartedAttributes(
            custom_task_id=task_id,
            custom_task_type=task_type,
            payload=JSONPayload(value=state),
        ),
    )


def build_task_progress_event(
    *,
    task_id: str,
    task_type: str,
    previous_state: object,
    next_state: object,
    consumer_has_baseline: bool,
) -> CustomTaskInProgress | None:
    if not consumer_has_baseline:
        payload: JSONPatchPayload | JSONPayload = JSONPayload(value=next_state)
    else:
        patches, encrypted_paths = make_json_patch(previous_state, next_state)
        if not patches:
            return None
        patch_payload = JSONPatchPayload(value=patches)
        patch_payload._encrypted_paths = encrypted_paths
        payload = patch_payload
    return CustomTaskInProgress(
        **create_base_event_fields(),
        attributes=CustomTaskInProgressAttributes(
            custom_task_id=task_id,
            custom_task_type=task_type,
            payload=payload,
        ),
    )


def build_task_completed_event(
    *,
    task_id: str,
    task_type: str,
    state: object,
) -> CustomTaskCompleted:
    return CustomTaskCompleted(
        **create_base_event_fields(),
        attributes=CustomTaskCompletedAttributes(
            custom_task_id=task_id,
            custom_task_type=task_type,
            payload=JSONPayload(value=state),
        ),
    )


def build_task_failed_event(
    *,
    task_id: str,
    task_type: str,
    message: str,
) -> CustomTaskFailed:
    return CustomTaskFailed(
        **create_base_event_fields(),
        attributes=CustomTaskFailedAttributes(
            custom_task_id=task_id,
            custom_task_type=task_type,
            failure=Failure(message=message),
        ),
    )


async def publish_task_lifecycle_events(events: Sequence[WorkflowEvent]) -> None:
    if not events:
        return
    context = require_task_lifecycle_event_context()
    try:
        await context.publish_events_batch(list(events))
    except (Exception, asyncio.CancelledError) as error:
        # One line, without the exception: the error propagates, and Temporal's activity worker
        # logs a failure's traceback when the activity completes (a requested cancellation only
        # at debug). A renderer handed this frame could print its locals, which hold the execution
        # and route tokens, and a message can echo a URL.
        logger.warning(
            "Failed to publish Harness task lifecycle events",
            error_type=type(error).__name__,
            event_count=len(events),
        )
        raise


__all__ = [
    "build_task_completed_event",
    "build_task_failed_event",
    "build_task_progress_event",
    "build_task_started_event",
    "publish_task_lifecycle_events",
    "require_task_lifecycle_event_context",
]
