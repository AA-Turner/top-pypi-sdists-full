"""Typed AMS guardrail catalog reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from ...models.ams_admin import Guardrail

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_UNSET = object()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


def _optional_text(value: object, name: str) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string or None")
    return value


def _rules(value: object) -> dict[str, Any]:
    if not isinstance(value, dict) or any(not isinstance(key, str) for key in value):
        raise ValueError("rules must be a string-keyed object")
    return dict(value)


class GuardrailsResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Guardrail]:
        value = self._client.get("/guardrails")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of guardrail objects")
        return [Guardrail.model_validate(item) for item in value]

    def get(self, guardrail_id: str) -> Guardrail | None:
        from ..ams_admin import _path_id

        value = self._client.get(f"/guardrails/{_path_id(guardrail_id, 'guardrail_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a guardrail object")
        return Guardrail.model_validate(value)

    def _write(self, value: object) -> Guardrail:
        if not isinstance(value, dict):
            raise ValueError("expected a guardrail object")
        return Guardrail.model_validate(value)

    def create(
        self,
        *,
        name: str,
        created_by_user_id: str,
        description: str | None = None,
        rules: dict[str, Any] | None = None,
    ) -> Guardrail:
        """Create one guardrail (``POST /guardrails``, 201).

        The server contract requires ``name`` and ``created_by_user_id`` from
        the caller; ``tenant_id`` is derived from the authenticated admin. A
        guardrail has no ``active`` flag and no ``config_version``, so there is
        nothing to enable, disable or version. Sent once: a transport timeout
        leaves the outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _optional_text(description, "description")
        if rules is not None:
            body["rules"] = _rules(rules)
        return self._write(self._client.post("/guardrails", json=body))

    def update(
        self,
        guardrail_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
        rules: object = _UNSET,
    ) -> Guardrail:
        """Partially update one guardrail (``PUT /guardrails/{id}``, 200).

        Only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it and
        ``rules={}`` to send an empty rule set. Sent once: a transport timeout
        leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        guardrail_id = _path_id(guardrail_id, "guardrail_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = _optional_text(description, "description")
        if rules is not _UNSET:
            body["rules"] = _rules(rules)
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/guardrails/{guardrail_id}", json=body))

    def delete(self, guardrail_id: str) -> None:
        """Delete one guardrail (``DELETE /guardrails/{id}``, 204, no body).

        The server guards one reference only: agents whose ``guardrail_ids``
        contain this id answer 409 and nothing is deleted. A policy whose
        ``guardrail_ids`` still names it is NOT guarded and is not repaired, so
        a later agent configuration read that resolves that policy fails. The
        row is hard-deleted (no soft delete, no undelete route) and only an
        audit row remains. Sent once: a transport timeout leaves the outcome
        unknown.
        """
        from ..ams_admin import _path_id

        value = self._client.delete(f"/guardrails/{_path_id(guardrail_id, 'guardrail_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted guardrail")
