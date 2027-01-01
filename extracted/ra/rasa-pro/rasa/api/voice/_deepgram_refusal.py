"""Deepgram's own reason for refusing a websocket connection."""

from http import HTTPStatus
from typing import Optional

import aiohttp

# Response header in which Deepgram says why it refused a connection.
ERROR_HEADER = "dg-error"


def deepgram_refusal_message(
    component_name: str,
    model: Optional[str],
    error: aiohttp.WSServerHandshakeError,
) -> Optional[str]:
    """Return an error message that gives Deepgram's reason for a refusal.

    Deepgram refuses an unknown model with a 403, which a generic message
    would report as a rejected key. Its ``dg-error`` header says what was
    actually wrong. A 401 is a bad key, so it is left to the generic message,
    which names the variable the key came from.

    Args:
        component_name: The component, e.g. ``deepgram TTS``.
        model: The model the connection asked for.
        error: The refused handshake.

    Returns:
        The message, or None when the refusal is a bad key or Deepgram gave
        no reason.
    """
    if error.status == HTTPStatus.UNAUTHORIZED:
        return None
    reason = error.headers.get(ERROR_HEADER) if error.headers else None
    if not reason:
        return None
    return (
        f"{component_name} refused the connection (HTTP {error.status}): "
        f"{reason} Requested model: '{model}'."
    )
