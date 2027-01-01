"""Shared M2M token lifecycle oracle used by offline and selected live tests."""

from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

from healthcloud_tenantadmin.errors import NetworkError, SDKError

Journal = Callable[[dict[str, str]], None]


@contextmanager
def owned_sdk(factory: Callable[[], Any]):
    sdk = factory()
    try:
        yield sdk
    finally:
        sdk.close()


def _require(condition: object, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def _call(label: str, operation: Callable[[], Any]) -> Any:
    try:
        return operation()
    except AssertionError:
        raise
    except NetworkError, SDKError:
        raise RuntimeError(f"M2M {label} failed") from None


def run_m2m_lifecycle(
    tokens: Any,
    *,
    name: str,
    scopes: list[str],
    environment: str,
    journal: Journal = lambda _entry: None,
) -> str:
    """Exercise one owned token without ever journaling either raw secret."""
    owned_id = ""
    revoked = False
    revoke_attempted = False
    try:
        try:
            created = _call("create", lambda: tokens.create(name=name, scopes=scopes, environment=environment))
        except Exception:
            journal({"token_id": "unknown", "outcome": "create-ambiguous-operator-review"})
            raise
        owned_id = str(created.get("id") or "")
        original = str(created.get("token") or "")
        if not owned_id:
            journal({"token_id": "unknown", "outcome": "create-response-missing-id-operator-review"})
            raise AssertionError("Create response omitted token ID")
        journal({"token_id": owned_id, "outcome": "created"})
        _require(original, "Create response omitted one-time token secret")

        listed = _call("list", tokens.list)
        # create returns `id`, the list returns the same token as `token_id`
        _require(
            sum((item.get("token_id") or item.get("id")) == owned_id for item in listed) == 1,
            "Owned token ID was not listed exactly once",
        )
        _require(
            _call("validate original", lambda: tokens.validate(token=original)).get("valid") is True,
            "Original token must be valid",
        )

        rotated_result = _call("rotate", lambda: tokens.rotate(owned_id))
        rotated = str(rotated_result.get("token") or "")
        _require(str(rotated_result.get("id") or "") == owned_id, "Rotate response changed token ID")
        _require(rotated and rotated != original, "Rotation must return a new one-time secret")
        journal({"token_id": owned_id, "outcome": "rotated"})
        _require(
            _call("validate rotated", lambda: tokens.validate(token=rotated)).get("valid") is True,
            "Rotated token must be valid",
        )
        _require(
            _call("validate old", lambda: tokens.validate(token=original)).get("valid") is False,
            "Original token must be invalid after rotation",
        )

        revoke_attempted = True
        result = _call("revoke", lambda: tokens.revoke(owned_id))
        _require(result.get("revoked") is True, "Revoke response must confirm revoked=true")
        revoked = True
        journal({"token_id": owned_id, "outcome": "revoked"})
        _require(
            _call("validate revoked", lambda: tokens.validate(token=rotated)).get("valid") is False,
            "Revoked token must validate as false",
        )
        return owned_id
    finally:
        if owned_id and not revoked and not revoke_attempted:
            try:
                result = _call("cleanup revoke", lambda: tokens.revoke(owned_id))
                _require(result.get("revoked") is True, "Cleanup revoke did not confirm revoked=true")
                journal({"token_id": owned_id, "outcome": "cleanup-revoked"})
            except Exception:
                journal({"token_id": owned_id, "outcome": "cleanup-failed-operator-review"})
                raise
        elif owned_id and revoke_attempted and not revoked:
            journal({"token_id": owned_id, "outcome": "revoke-ambiguous-operator-review"})
