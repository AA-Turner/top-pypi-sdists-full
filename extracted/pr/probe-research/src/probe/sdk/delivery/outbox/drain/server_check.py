"""ServerCheck: can Probe's server be reached at all? Asked while another process has the writes and nothing moves: that one
may only wait for the network."""

from __future__ import annotations

import json
import os
import time

from probe.sdk.delivery.journal.journal import Journal

_ASK_AGAIN_SECONDS = 5.0
_REQUEST_SECONDS = 2.0


class ServerCheck:
    def __init__(self) -> None:
        self._asked_at = float("-inf")
        self._is_unreachable = False

    def is_unreachable(self, queues: list[Journal]) -> bool:
        """False too when there is nobody to ask: no write here names its server."""
        if time.monotonic() - self._asked_at >= _ASK_AGAIN_SECONDS:
            base_url = next((url for url in map(_find_base_url, queues) if url), None)
            self._is_unreachable = base_url is not None and not _has_answered(base_url)
            self._asked_at = time.monotonic()
        return self._is_unreachable


def _find_base_url(queue: Journal) -> str | None:
    """The server of one queued write; a queue is one key's."""
    try:
        with os.scandir(queue.ops_dir) as files:
            for file in files:
                if file.name.endswith(".json"):
                    with open(file.path, encoding="utf-8") as handle:
                        return (json.load(handle).get("context") or {}).get("base_url")
    except (OSError, ValueError, AttributeError):
        pass  # sent meanwhile
    return None


def _has_answered(base_url: str) -> bool:
    """Any answer will do, a refusal too. By the way the drain's own requests take: a fenced agent has no other."""
    import httpx

    from probe.foundation.request_identity.surface import Surface
    from probe.foundation.tls.tls import ssl_context
    from probe.sdk.delivery.transport.relay import RetiredHereError, pick_http_transport

    try:
        relay = pick_http_transport(Surface.SDK.value)
        with httpx.Client(transport=relay, trust_env=relay is None, verify=ssl_context(), timeout=_REQUEST_SECONDS) as client:
            client.get(f"{base_url.rstrip('/')}/v1/server/features")
        return True
    except RetiredHereError:
        return True  # this computer's own switch: says nothing about the server
    except httpx.TransportError:
        return False
    except Exception:  # noqa: BLE001 -- a bad address: not the network's fault
        return True
