"""The view of a skipped collect step that prompts render.

A leaf module, so ``prompts/`` can import it without loading the turn
context, which in turn reads prompt code.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class SkippedCollectView(BaseModel):
    """A collect step skipped this user turn because the value was already set.

    Surfaced in the same-turn ``### Already collected (do not re-ask)``
    notice and reminder after tool results. ``display_value`` is prompt-safe
    (PII redacted the same way as Memory).
    """

    model_config = ConfigDict(frozen=True)

    field_name: str
    display_value: str
