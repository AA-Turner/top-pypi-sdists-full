"""The per-turn context, shared by every Mantle layer.

Callers import the context from the package::

    from rasa.mantle.turn_context import MessageTurnContext, current_turn_context

The names are resolved lazily on first access. Importing a submodule runs this
file first, so loading ``context`` eagerly would pull the whole turn machinery
(delivery, hooks, prompts) into dependency-free leaves such as
``response_metadata``, ``skipped_collects`` and ``segmenter.loader``, and bring
back the import cycle with ``prompts``.

Modules:

- ``context``: ``MessageTurnContext`` and ``current_turn_context``
- ``response_metadata``: response provenance labels and metadata keys
- ``skipped_collects``: ``SkippedCollectView``
- ``output``: ``ResponseDelivery``, which delivers replies
- ``builder_tool_stream_session``: ``BuilderToolStreamSession``, the open
  builder-tool stream
- ``cancellation``, ``pending_input``, ``latency``: stop signals, queued input,
  first-output timing
- ``sentence_channel`` and ``segmenter``: sending a reply one sentence at a time
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from rasa.mantle.turn_context.context import (
        MessageTurnContext,
        current_turn_context,
        skipped_collects_for_current_turn,
    )

__all__ = [
    "MessageTurnContext",
    "current_turn_context",
    "skipped_collects_for_current_turn",
]

_LAZY_EXPORTS = frozenset(__all__)


def __getattr__(name: str) -> Any:
    """Load the context names on first use; see the module docstring."""
    if name in _LAZY_EXPORTS:
        from rasa.mantle.turn_context import context

        return getattr(context, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
