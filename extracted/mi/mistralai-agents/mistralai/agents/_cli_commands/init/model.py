"""The model the new project's agent runs on: one that the install it calls serves."""

from __future__ import annotations

import httpx

from mistralai.client import Mistral, errors, models

DEFAULT_MODEL = "mistral-large-latest"
_PREFERRED_MODELS = (DEFAULT_MODEL, "mistral-medium-latest", "mistral-small-latest")
_TIMEOUT_MS = 10_000


def served_model(api_root: str, api_key: str, *, transport: httpx.BaseTransport | None = None) -> str | None:
    """A model ``api_root`` serves for chat with tools, the largest preferred first, or None if it cannot tell."""
    try:
        with httpx.Client(transport=transport, follow_redirects=True) as http:
            client = Mistral(api_key=api_key, server_url=api_root, client=http, timeout_ms=_TIMEOUT_MS)
            listed = client.models.list(timeout_ms=_TIMEOUT_MS)
    except (errors.SDKError, errors.ResponseValidationError, errors.NoResponseError, httpx.HTTPError):
        return None
    cards = [
        card
        for card in listed.data or []
        if isinstance(card, models.BaseModelCard | models.FTModelCard) and _runs_an_agent(card)
    ]
    names = {name for card in cards for name in (card.id, *(card.aliases or []))}
    for preferred in _PREFERRED_MODELS:
        if preferred in names:
            return preferred
    return cards[0].id if cards else None


def _runs_an_agent(card: models.BaseModelCard | models.FTModelCard) -> bool:
    if isinstance(card, models.FTModelCard) and card.archived:
        return False
    return bool(card.capabilities.completion_chat and card.capabilities.function_calling)
