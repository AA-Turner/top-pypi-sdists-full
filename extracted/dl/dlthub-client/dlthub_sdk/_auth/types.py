"""What an auth step returns, free of any generated type."""

from __future__ import annotations

# Python internals
from dataclasses import dataclass, field


@dataclass(frozen=True)
class DeviceFlowStart:
    """What the auth service hands back to begin a device-code login.

    Attributes:
        device_code: Identifies this attempt when polling, and to ``--resume``.
        user_code: The short code that the person types into the browser.
        verification_uri: Where the person types it.
        verification_uri_complete: The same page with the code prefilled.
        interval: Seconds the service asks callers to wait between polls.
    """

    device_code: str
    user_code: str
    verification_uri: str
    verification_uri_complete: str
    interval: int


@dataclass(frozen=True)
class Tokens:
    """A completed login.

    Attributes:
        access_token: The JWT to present to the runtime.
        refresh_token: Exchanged for a new pair when the JWT expires.
    """

    access_token: str
    refresh_token: str


@dataclass(frozen=True)
class Pending:
    """No person approved the device code yet. The caller polls again.

    A protocol state and not a failure, so the transport returns it and does not
    raise it. Only the caller knows how long to wait.

    Attributes:
        slow_down: The service asked the caller to poll less often (RFC 8628 §3.5).
    """

    slow_down: bool = False


@dataclass(frozen=True)
class TokenClaims:
    """The claims read from an access token.

    Decoded, not verified: the runtime verifies signatures, and a client that
    rejects its own token strands the caller. These claims decide when to
    refresh, never what the caller can do.

    Attributes:
        email: The email of the caller.
        user_id: The ``sub`` claim.
        expires_at: The ``exp`` claim as a unix timestamp, or ``None``.
        feature_flags: Flags that the runtime enabled for this caller.
    """

    email: str
    user_id: str
    expires_at: int | None
    feature_flags: tuple[str, ...] = field(default=())
