"""Default Deepgram websocket endpoint, optionally taken from the environment."""

from __future__ import annotations

import os

from rasa.shared.constants import DEEPGRAM_BASE_URL_ENV_VAR


def deepgram_default_endpoint(path: str, fallback: str) -> str:
    """Return the default Deepgram endpoint for ``path``.

    Uses ``DEEPGRAM_BASE_URL`` when it is set, so a proxy that serves the
    Deepgram API can be used without editing config files. An endpoint written
    in config still wins, because it is merged over this default.

    Args:
        path: API path, for example ``/v1/listen``.
        fallback: Endpoint to use when the variable is unset or empty.

    Returns:
        A full ``wss://`` URL.
    """
    base_url = os.environ.get(DEEPGRAM_BASE_URL_ENV_VAR, "").strip()
    if not base_url:
        return fallback
    if "://" not in base_url:
        base_url = f"wss://{base_url}"
    return f"{base_url.rstrip('/')}{path}"


def deepgram_listen_url(endpoint: str, api_version: str) -> str:
    """Return the listen URL for a configured Deepgram ASR endpoint.

    A ``ws://`` or ``wss://`` URL is used as is. A bare host, the format
    older configs used, gets ``wss://`` and the listen path of the engine's
    API version.

    Args:
        endpoint: The configured endpoint, a URL or a host.
        api_version: The engine's API version, for example ``v1``.

    Returns:
        A full websocket URL, without query parameters.
    """
    if endpoint.startswith(("ws://", "wss://")):
        return endpoint
    return f"wss://{endpoint}/{api_version}/listen"
