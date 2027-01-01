"""The signed-in user's session and its JSON conversions."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field, replace
from typing import Any

from ovok_sdk.auth.access_token import AccessToken, expires_at_for
from ovok_sdk.auth.token_endpoint import TokenResponse


@dataclass(frozen=True)
class OvokReference:
    """A FHIR reference to a resource.

    Attributes:
        reference: Relative reference, such as `Patient/123`.
        display: Human-readable label, when the API sends one.
    """

    reference: str
    display: str | None = None


@dataclass(frozen=True)
class Session:
    """The signed-in user's tokens, project and profile.

    Attributes:
        access_token: Bearer token; never shown in `repr`.
        refresh_token: Token that renews the session, if any; never shown in `repr`.
        expires_at_ms: Access-token expiry in epoch milliseconds.
        project: The project the user signed in to.
        profile: The user's profile resource, such as a Patient or Practitioner.
    """

    access_token: str = field(repr=False)
    refresh_token: str | None = field(repr=False)
    expires_at_ms: int
    project: OvokReference
    profile: OvokReference

    def is_stale_at(self, now_ms: int) -> bool:
        """Whether the access token is within a minute of expiring at `now_ms`."""
        return AccessToken(self.access_token, self.expires_at_ms).is_stale_at(now_ms)


def session_from_login(tokens: Mapping[str, Any], now_ms: int) -> Session:
    """Build a session from a sign-in response.

    Args:
        tokens: The camelCase body every Ovok sign-in route answers with.
        now_ms: Current time in epoch milliseconds.

    Returns:
        The new session.
    """
    return Session(
        access_token=tokens["accessToken"],
        refresh_token=tokens.get("refreshToken"),
        expires_at_ms=expires_at_for(tokens["expiresIn"], now_ms),
        project=reference_from_json(tokens["project"]),
        profile=reference_from_json(tokens["profile"]),
    )


def session_after_refresh(session: Session, response: TokenResponse, now_ms: int) -> Session:
    """Return `session` with the tokens from a refresh, keeping the old refresh token if none came back."""
    return replace(
        session,
        access_token=response.access_token,
        refresh_token=response.refresh_token or session.refresh_token,
        expires_at_ms=expires_at_for(response.expires_in, now_ms),
    )


def reference_from_json(value: Mapping[str, Any]) -> OvokReference:
    """Read a reference from its FHIR JSON shape."""
    return OvokReference(value["reference"], value.get("display"))


def reference_to_json(reference: OvokReference) -> dict[str, Any]:
    """Write a reference in its FHIR JSON shape."""
    return {"reference": reference.reference, "display": reference.display}
