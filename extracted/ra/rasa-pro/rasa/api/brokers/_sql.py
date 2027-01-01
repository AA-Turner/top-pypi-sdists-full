"""Private SQL helpers shared by published broker implementations."""

from __future__ import annotations

from typing import Any
from urllib import parse

from sqlalchemy.engine import URL


def build_db_url(
    dialect: str = "sqlite",
    host: str | None = None,
    port: int | None = None,
    db: str = "events.db",
    username: str | None = None,
    password: str | None = None,
    query: dict[str, Any] | None = None,
) -> str | URL:
    """Build an SQLAlchemy URL without depending on a CALM tracker store."""
    if host and "://" in host:
        return host
    if host:
        parsed = parse.urlsplit(f"scheme://{host}")
        port = parsed.port or port
        host = parsed.hostname or host

    return URL.create(
        dialect,
        username=username,
        password=password,
        host=host,
        port=port,
        database=db,
        query=query or {},
    )
