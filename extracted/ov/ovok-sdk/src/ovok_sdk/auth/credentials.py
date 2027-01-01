"""The interface that supplies bearer tokens to requests."""

from __future__ import annotations

from typing import Protocol


class Credentials(Protocol):
    """Supplies the bearer token for each request and renews it on demand."""

    def access_token(self) -> str | None:
        """Return the current access token, or None when there is none."""
        ...

    def refresh(self) -> bool:
        """Renew the token; return whether a new one is available."""
        ...


class _NoCredentials:
    def access_token(self) -> None:
        return None

    def refresh(self) -> bool:
        return False


NO_CREDENTIALS: Credentials = _NoCredentials()
