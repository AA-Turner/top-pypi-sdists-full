"""CALM compatibility wrapper for the v1 REST channel."""

from __future__ import annotations

import rasa.api.channels.v1.rest as _v1
from rasa.core.channels.channel import InputChannel, OutputChannel


class OutageRecordingCollector(_v1.OutageRecordingCollector, OutputChannel):
    """Compatibility import for the collector that answers a store outage."""


class _RestOutputChannel(_v1._RestOutputChannel, OutputChannel):
    """Compatibility import for the built-in REST output channel."""


class RestInput(_v1.RestInput, InputChannel):
    """Compatibility import for the v1 RestInput channel."""

    def _rest_output_channel_class(self) -> type:
        # Looked up at call time so subclasses in other modules (for example
        # ``CmdlineInput``) and test patches on this module are honoured.
        return _RestOutputChannel

    def _queue_output_channel_class(self) -> type:
        return QueueOutputChannel


class QueueOutputChannel(_v1.QueueOutputChannel, OutputChannel):
    """Compatibility import for the v1 QueueOutputChannel."""


def __getattr__(name: str) -> object:
    """Re-export helpers from the published channel module."""
    return getattr(_v1, name)
