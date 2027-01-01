"""OAuth access tokens and their expiry."""

from __future__ import annotations

from dataclasses import dataclass, field

from ovok_sdk.clock import MS_PER_SECOND

REFRESH_MARGIN_MS = 60_000


def expires_at_for(expires_in_seconds: float, now_ms: int) -> int:
    """Return the epoch-millisecond expiry of a token that lives `expires_in_seconds` from `now_ms`."""
    return now_ms + round(expires_in_seconds * MS_PER_SECOND)


@dataclass(frozen=True)
class AccessToken:
    """A bearer token and when it expires.

    Attributes:
        value: The token; never shown in `repr`.
        expires_at_ms: Expiry in epoch milliseconds.
    """

    value: str = field(repr=False)
    expires_at_ms: int

    def is_stale_at(self, now_ms: int) -> bool:
        """Stale a minute early, so a token never expires between the check and the request."""
        return now_ms >= self.expires_at_ms - REFRESH_MARGIN_MS
