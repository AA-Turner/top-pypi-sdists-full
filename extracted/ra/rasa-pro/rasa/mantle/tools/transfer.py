"""Request a voice transfer from a custom tool."""

from __future__ import annotations

from copy import deepcopy
from typing import Any, Mapping

from rasa.api.channels.v1.transfer import (
    TransferError,
    TransferNotSupported,
    TransferRequest,
)
from rasa.mantle.tools.decorator import ToolContext

__all__ = ["transfer", "TransferError", "TransferNotSupported"]


async def transfer(
    *,
    tool_context: ToolContext,
    target: str | None = None,
    context: Mapping[str, Any] | None = None,
) -> None:
    """Stage a transfer to run after the custom tool returns successfully.

    Args:
        tool_context: Context injected into the custom tool.
        target: Destination URI, or ``None`` to use the provider default.
        context: Channel-specific handoff data, or ``None``.

    Raises:
        TransferError: When the request is invalid or cannot be staged.
        TransferNotSupported: When the output channel cannot transfer.
    """
    from rasa.mantle.turn_context import current_turn_context

    if not tool_context._allow_transfer:
        raise TransferError("Transfer is available only in a dispatched custom tool.")
    turn = current_turn_context()
    if tool_context._handle is not turn.tracker_handle:
        raise TransferError("The tool context does not belong to the current turn.")
    if turn.is_cancelled or turn.is_interrupted:
        raise TransferError("The turn was interrupted before transfer.")
    if turn.tracker_handle.pending_tool_confirmation is not None:
        raise TransferError("A tool confirmation is pending.")
    if tool_context._transfer_request is not None:
        raise TransferError("The tool has already requested a transfer.")
    try:
        turn.output_channel.validate_transfer(target, context)
    except TransferError:
        raise
    except Exception as exc:
        raise TransferError(
            "The channel could not validate the transfer request."
        ) from exc
    tool_context._transfer_request = TransferRequest(
        target=target,
        context=deepcopy(context),
    )
