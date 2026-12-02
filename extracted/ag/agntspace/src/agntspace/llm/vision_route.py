"""One rule for "which model should describe this image for a chat turn".

``complete_vision`` with ``model=None`` lands on the facade's ACTIVE
provider — in a hybrid deployment the local Ollama stack, whose
VRAM-budgeted auto-pick is a small model that cannot OCR dense content,
while the turn itself may be answered by a natively-multimodal cloud
model (2026-08-27: a contact spreadsheet described by gemma3:4b while
gpt-5.6-terra answered the turn, and the reply honestly called the image
unreadable). The rule, shared by every chat-shaped describe hop (web WS
attachments, channel attachment-intent) so the two can never drift:
resolve the model the interactive turn itself resolves to (force_cloud,
mirroring chat), and use it explicitly IFF the router says it has the
vision capability. Every failure path returns None — the caller's
provider-default behavior, exactly as before this helper existed.
"""

from __future__ import annotations

import logging
from typing import Any

log = logging.getLogger(__name__)


def resolve_turn_vision_model(model_router: Any) -> str | None:
    """The turn's own resolved model when it can see, else None. Never raises."""
    if model_router is None:
        return None
    try:
        resolved = model_router.resolve(None, force_cloud=True)
        if resolved and model_router.capability_ok("vision", model=resolved):
            return str(resolved)
    except Exception:  # noqa: BLE001 — routing is best-effort
        log.debug("turn vision-route resolution failed — provider default", exc_info=True)
    return None
