"""Checks the tokens of a session signed in to by another client, for `ovok.auth.adopt_session`."""

from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from ovok_sdk.errors import OvokErrorDetails, OvokValidationError
from ovok_sdk.values import finite_number

FHIR_REFERENCE = re.compile(r"[A-Za-z]+/[A-Za-z0-9\-.]{1,64}")
DUE_AT_ONCE_SECONDS = 0
NO_PROJECT = {"reference": ""}


def login_tokens_from_adopted(adopted: Mapping[str, Any]) -> dict[str, Any]:
    """Turn an adopted session into the body of a sign-in response.

    Args:
        adopted: `accessToken`, `profile` and optional `refreshToken`, `expiresIn` and `project`.

    Returns:
        The tokens `UserSession.begin` takes.

    Raises:
        OvokValidationError: A field is missing or malformed.
    """
    project = adopted.get("project")
    return {
        "accessToken": _required_text("accessToken", adopted.get("accessToken")),
        "refreshToken": _optional_text("refreshToken", adopted.get("refreshToken")),
        "expiresIn": _expires_in_seconds(adopted.get("expiresIn", DUE_AT_ONCE_SECONDS)),
        "profile": _checked_reference("profile", adopted.get("profile")),
        "project": NO_PROJECT if project is None else _checked_reference("project", project),
    }


def _rejection(problem: str) -> OvokValidationError:
    return OvokValidationError(OvokErrorDetails(f"Cannot adopt the session: {problem}."))


def _required_text(field: str, value: Any) -> str:
    if isinstance(value, str) and value:
        return value
    raise _rejection(f"{field} must be a non-empty string")


def _optional_text(field: str, value: Any) -> str | None:
    return None if value is None else _required_text(field, value)


def _expires_in_seconds(value: Any) -> float:
    seconds = finite_number(value)
    if seconds is not None and seconds >= 0:
        return seconds
    raise _rejection("expiresIn must be a number of seconds, zero or more")


def _checked_reference(field: str, value: Any) -> dict[str, Any]:
    reference = value.get("reference") if isinstance(value, Mapping) else None
    if not isinstance(reference, str) or not FHIR_REFERENCE.fullmatch(reference):
        raise _rejection(f"{field}.reference must be a FHIR reference like ResourceType/id")
    display = value.get("display")
    if display is not None and not isinstance(display, str):
        raise _rejection(f"{field}.display must be a string or null")
    return {"reference": reference, "display": display}
