"""Internal helpers for building Mantle insertion-point hook payloads."""

from __future__ import annotations

import json
from typing import Any, Mapping, Optional, Tuple

from rasa.mantle.hooks.exceptions import HookExecutionError
from rasa.mantle.hooks.payloads import ChannelInfo


def ensure_json_serializable_tool_call_metadata(
    metadata: Mapping[str, Any],
) -> None:
    """Reject hook MCP metadata that cannot be stored or sent as JSON."""
    try:
        json.dumps(dict(metadata))
    except (TypeError, ValueError) as exc:
        raise HookExecutionError(
            "Tool-call metadata must be JSON-serializable."
        ) from exc


def output_channel_name(output_channel: object) -> Optional[str]:
    """Best-effort channel name for hook payloads (tolerates test doubles)."""
    name_attr = getattr(output_channel, "name", None)
    if callable(name_attr):
        try:
            return str(name_attr())
        except Exception:
            return type(output_channel).__name__
    if isinstance(name_attr, str):
        return name_attr
    return type(output_channel).__name__


def hook_identity() -> Tuple[str, ChannelInfo]:
    """Return ``(sender_id, channel)`` from the ambient turn context.

    ``MessageTurnContext`` always carries ``sender_id`` and ``output_channel``,
    so this only reads those fields. Callers must run inside an established
    turn; outside one, :func:`current_turn_context` raises ``LookupError``.
    """
    from rasa.mantle.turn_context import current_turn_context

    ctx = current_turn_context()
    return ctx.sender_id, ChannelInfo(name=output_channel_name(ctx.output_channel))
