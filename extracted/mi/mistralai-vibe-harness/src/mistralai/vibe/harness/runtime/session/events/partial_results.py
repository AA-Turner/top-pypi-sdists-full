"""Produce the canonical event that shows a running tool's partial result on its result entry."""

from ....app_server.session import HistoryEntryPatchedEvent, JsonPatchAddOperation
from ...capabilities.models import ProvidedToolInvocationSucceeded
from .completion import TRANSIENT_BATCH_MARKER
from .production import build_public_tool_result
from .state import SessionEventBatch


def build_tool_partial_result_batch(
    *,
    entry_id: str,
    entry_index: int,
    partial: ProvidedToolInvocationSucceeded,
    emitted_at: int,
    sequence: int,
) -> SessionEventBatch:
    """Set `result` on a generating tool result entry to `partial`, as a transient batch.

    The value is the one the completed entry would show for this result, so a client renders a
    running tool as it renders a finished one. Each update replaces the previous one. The batch is
    transient: the Runtime does not retain it, and the completed entry, with the final result,
    replaces it in history.
    """

    public_result, _ = build_public_tool_result(partial.to_core_result())
    return SessionEventBatch(
        batch_id=f"{entry_id}{TRANSIENT_BATCH_MARKER}partial-result:{sequence}",
        emitted_at=emitted_at,
        events=[
            HistoryEntryPatchedEvent(
                entry_id=entry_id,
                entry_index=entry_index,
                patches=[JsonPatchAddOperation(path="/result", value=public_result)],
            )
        ],
    )


__all__ = ["build_tool_partial_result_batch"]
