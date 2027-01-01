"""Pure-FASM `fastapi.middleware.cors` marker (`CORSMiddleware`)."""

from __future__ import annotations


class CORSMiddleware:
    """CORS marker; `fastapi._format_http_response` emits permissive CORS headers."""

    def __init__(self) -> None:
        return
