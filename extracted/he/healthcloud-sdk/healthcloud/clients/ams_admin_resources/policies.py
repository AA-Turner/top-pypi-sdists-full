"""Typed AMS policy catalog reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Policy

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


def _guardrail_ids(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError("guardrail_ids must be a list of nonblank strings")
    return [item for item in value if isinstance(item, str)]


class PoliciesResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Policy]:
        value = self._client.get("/policies")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of policy objects")
        return [Policy.model_validate(item) for item in value]

    def get(self, policy_id: str) -> Policy | None:
        from ..ams_admin import _path_id

        value = self._client.get(f"/policies/{_path_id(policy_id, 'policy_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a policy object")
        return Policy.model_validate(value)

    def _write(self, value: object) -> Policy:
        if not isinstance(value, dict):
            raise ValueError("expected a policy object")
        return Policy.model_validate(value)

    def create(
        self,
        *,
        name: str,
        department_id: str,
        created_by_user_id: str,
        description: str | None = None,
        content: str | None = None,
        guardrail_ids: list[str] | tuple[str, ...] | None = None,
    ) -> Policy:
        """Create one policy (``POST /policies``, 201).

        The server contract requires ``name``, ``department_id`` and
        ``created_by_user_id`` from the caller; ``tenant_id`` is derived from
        the authenticated admin. The server does not validate that
        ``guardrail_ids`` reference real guardrails. Sent once: a transport
        timeout leaves the outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "department_id": _required_text(department_id, "department_id"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _optional_text(description, "description")
        if content is not None:
            body["content"] = _required_text(content, "content")
        if guardrail_ids is not None:
            body["guardrail_ids"] = _guardrail_ids(guardrail_ids)
        return self._write(self._client.post("/policies", json=body))

    def update(
        self,
        policy_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
        content: object = _UNSET,
        guardrail_ids: object = _UNSET,
        active: object = _UNSET,
    ) -> Policy:
        """Partially update one policy (``PUT /policies/{id}``, 200).

        Only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it,
        ``content=None`` to clear it, ``guardrail_ids=[]`` to clear the
        guardrail list, and ``active`` to flip the lifecycle flag. Sent once:
        a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        policy_id = _path_id(policy_id, "policy_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = _optional_text(description, "description")
        if content is not _UNSET:
            body["content"] = _optional_text(content, "content")
        if guardrail_ids is not _UNSET:
            body["guardrail_ids"] = _guardrail_ids(guardrail_ids)
        if active is not _UNSET:
            if not isinstance(active, bool):
                raise ValueError("active must be a boolean")
            body["active"] = active
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/policies/{policy_id}", json=body))

    def delete(self, policy_id: str) -> None:
        """Delete one policy (``DELETE /policies/{id}``, 204, no body).

        The server answers 404 when the policy does not exist in the
        tenant. Sent once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        value = self._client.delete(f"/policies/{_path_id(policy_id, 'policy_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted policy")
