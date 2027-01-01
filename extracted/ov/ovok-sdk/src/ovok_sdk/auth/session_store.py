"""Persistence of the user session in `OvokStorage`."""

from __future__ import annotations

import json
from typing import Any

from ovok_sdk.auth.session import Session, reference_from_json, reference_to_json
from ovok_sdk.storage import OvokStorage
from ovok_sdk.values import finite_number

SESSION_KEY = "ovok:{tenant_code}:session"


class SessionStore:
    """Keeps the session as JSON in the TypeScript SDK's shape, so stores are interchangeable.

    Args:
        storage: Where the session is kept.
        key: Storage key of the session.
    """

    def __init__(self, storage: OvokStorage, key: str) -> None:
        self._storage = storage
        self._key = key

    @classmethod
    def for_tenant(cls, storage: OvokStorage, tenant_code: str) -> SessionStore:
        """One key per tenant, so clearing a session never touches anything else in shared storage."""
        return cls(storage, SESSION_KEY.format(tenant_code=tenant_code))

    def load(self) -> Session | None:
        """Return the stored session, or None when none is stored or it is unreadable."""
        raw = self._storage.get_item(self._key)
        return None if raw is None else _session_from_json(raw)

    def save(self, session: Session) -> None:
        """Store `session`, replacing any earlier one."""
        self._storage.set_item(self._key, json.dumps(session_to_json(session)))

    def clear(self) -> None:
        """Delete the stored session."""
        self._storage.remove_item(self._key)


def session_to_json(session: Session) -> dict[str, Any]:
    """Write `session` in the TypeScript SDK's stored shape."""
    return {
        "accessToken": session.access_token,
        "refreshToken": session.refresh_token,
        "expiresAt": session.expires_at_ms,
        "project": reference_to_json(session.project),
        "profile": reference_to_json(session.profile),
    }


def session_from_json(value: Any) -> Session | None:
    """Read a session from its stored shape; None when `value` is not a complete session."""
    return _session_from(value) if _is_complete(value) else None


def _session_from_json(raw: str) -> Session | None:
    try:
        value = json.loads(raw)
    except ValueError:
        return None
    return session_from_json(value)


def _session_from(value: dict[str, Any]) -> Session:
    return Session(
        access_token=value["accessToken"],
        refresh_token=value.get("refreshToken"),
        expires_at_ms=value["expiresAt"],
        project=reference_from_json(value["project"]),
        profile=reference_from_json(value["profile"]),
    )


def _is_complete(value: Any) -> bool:
    return (
        isinstance(value, dict)
        and isinstance(value.get("accessToken"), str)
        and finite_number(value.get("expiresAt")) is not None
        and _is_reference(value.get("project"))
        and _is_reference(value.get("profile"))
    )


def _is_reference(value: Any) -> bool:
    return isinstance(value, dict) and isinstance(value.get("reference"), str)
