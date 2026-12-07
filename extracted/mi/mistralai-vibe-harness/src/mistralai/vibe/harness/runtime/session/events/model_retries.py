"""Produce the canonical event that shows the model call retry a Turn waits for."""

from ....app_server.session import RetryState, SessionRetryUpdatedEvent
from ...completion.retry_notices import ModelCallRetry
from .completion import TRANSIENT_BATCH_MARKER
from .state import SessionEventBatch


def build_model_retry_batch(
    *,
    action_id: str,
    turn_id: str,
    retry: ModelCallRetry | None,
    emitted_at: int,
    sequence: int,
) -> SessionEventBatch:
    """Set the retry state of call `action_id` in Turn `turn_id` to `retry`, or clear that
    call's retry, as a transient batch.

    The batch is live output, like a streaming delta: the Runtime does not retain it, and a
    Turn's end clears the retry state in every client.
    """

    return SessionEventBatch(
        batch_id=f"{action_id}{TRANSIENT_BATCH_MARKER}retry:{sequence}",
        emitted_at=emitted_at,
        events=[
            SessionRetryUpdatedEvent(
                retrying=None
                if retry is None
                else RetryState(
                    turn_id=turn_id,
                    call_id=action_id,
                    category=retry.category,
                    detail=retry.detail,
                    retry_at=retry.retry_at,
                    retry_attempt=retry.retry_attempt,
                ),
                # A clear names its call, so a reader keeps a later call's retry.
                call_id=action_id if retry is None else None,
            )
        ],
    )


__all__ = ["build_model_retry_batch"]
