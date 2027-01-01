"""Optional ontology capability, independent of connection and secret providers."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Protocol, runtime_checkable
from urllib.parse import unquote

import httpx


def ontology_url(value: str, *, managed: bool = False) -> str:
    if (
        not value
        or len(value) > 4096
        or any(ord(char) < 33 or ord(char) == 127 for char in value)
        or any(char in value for char in "\\?#")
    ):
        raise ValueError("Invalid ontology URL.")
    try:
        url = httpx.URL(value)
    except httpx.InvalidURL:
        raise ValueError("Invalid ontology URL.") from None
    if (
        url.scheme not in ({"https"} if managed else {"http", "https"})
        or not url.host
        or url.userinfo
        or url.query
        or url.fragment
        or any(segment in {".", ".."} for segment in unquote(url.path).split("/"))
    ):
        raise ValueError("Invalid ontology URL.")
    return str(url).rstrip("/") + "/"


def bearer_value(value: str) -> str:
    if not value or len(value) > 16_384 or any(not 33 <= ord(char) <= 126 for char in value):
        raise ValueError("Invalid ontology credential.")
    return value


@dataclass(frozen=True, slots=True)
class OntologyCredentials:
    ontology_url: str
    access_token: str = field(repr=False)
    expires_at: datetime | None = None


@runtime_checkable
class OntologyCredentialsProvider(Protocol):
    def get_ontology_credentials(self) -> OntologyCredentials: ...
