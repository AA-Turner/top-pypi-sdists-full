"""CALM compatibility wrapper for the v1 socketio channel."""

from __future__ import annotations

from typing import TYPE_CHECKING

import rasa.api.channels.v1.socketio as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel

if TYPE_CHECKING:
    from rasa.api.channels.v1.socketio import SocketBlueprint as SocketBlueprint


class SocketIOOutput(_v1.SocketIOOutput, OutputChannel):
    """Compatibility import for the v1 SocketIOOutput channel."""


class SocketIOInput(_v1.SocketIOInput, InputChannel):  # type: ignore[misc]
    """Compatibility import for the v1 SocketIOInput channel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
