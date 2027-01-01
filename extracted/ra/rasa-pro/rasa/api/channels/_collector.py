"""Private marker shared by collecting output channel API versions."""

from __future__ import annotations

from typing import Any


class CollectingOutputChannelMarker:
    """Identify collectors without pinning host code to a published version."""

    messages: list[dict[str, Any]]
