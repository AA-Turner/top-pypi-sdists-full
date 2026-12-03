"""The claims of an access token, read without verification."""

from __future__ import annotations

# Python internals
import time

# Other libraries
import jwt
from jwt import PyJWTError

# Current package
from dlthub_sdk._auth.types import TokenClaims
from dlthub_sdk.errors import NotAuthenticated

#: A token this close to expiry counts as expired, so a call cannot race the
#: deadline between the check and the arrival of the request at the runtime.
EXPIRY_MARGIN_SECONDS = 60


def decode_token(token: str | bytes) -> TokenClaims:
    """Read the claims out of an access token without verifying it.

    Args:
        token: The encoded JWT.

    Returns:
        Its claims.

    Raises:
        NotAuthenticated: The token does not decode, or omits a claim that the
            runtime always sets.
    """
    raw = token.encode("utf-8") if isinstance(token, str) else token
    try:
        payload = jwt.decode(
            raw,
            key="",
            algorithms=["EdDSA"],
            options={
                "verify_signature": False,
                "verify_exp": False,
                "verify_aud": False,
            },
        )
    except PyJWTError as e:
        raise NotAuthenticated("the access token did not decode") from e

    flags = payload.get("feature_flags") or []
    try:
        return TokenClaims(
            email=payload["email"],
            user_id=payload["sub"],
            expires_at=payload.get("exp"),
            feature_flags=tuple(f for f in flags if isinstance(f, str)),
        )
    except (KeyError, TypeError) as e:
        raise NotAuthenticated(
            "the access token has no value for a required claim"
        ) from e


def is_expiring(
    claims: TokenClaims, *, margin_seconds: int = EXPIRY_MARGIN_SECONDS
) -> bool:
    """Return whether a token is expired or expires within the margin.

    Args:
        claims: The claims of the token.
        margin_seconds: How many seconds early the expiry counts.

    Returns:
        ``True`` when the caller must refresh it. A token with no ``exp`` never
        expires on its own, so the result is ``False``.
    """
    if claims.expires_at is None:
        return False
    return claims.expires_at - margin_seconds <= time.time()
