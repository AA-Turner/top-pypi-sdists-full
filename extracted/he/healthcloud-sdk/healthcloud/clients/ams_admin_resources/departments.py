"""Typed AMS department reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Department

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_UNSET = object()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


def _suite_ids(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError("required_eval_suite_ids must be a list of nonblank strings")
    return [item for item in value if isinstance(item, str)]


class DepartmentsResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Department]:
        value = self._client.get("/departments")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of department objects")
        return [Department.model_validate(item) for item in value]

    def get(self, department_id: str) -> Department:
        from ..ams_admin import _path_id

        value = self._client.get(f"/departments/{_path_id(department_id, 'department_id')}")
        if not isinstance(value, dict):
            raise ValueError("expected a department object")
        return Department.model_validate(value)

    def _write(self, value: object) -> Department:
        if not isinstance(value, dict):
            raise ValueError("expected a department object")
        return Department.model_validate(value)

    def create(
        self,
        *,
        name: str,
        created_by_user_id: str,
        description: str | None = None,
        parent_department_id: str | None = None,
        key: str | None = None,
        required_eval_suite_ids: list[str] | tuple[str, ...] | None = None,
    ) -> Department:
        """Create one department (``POST /departments``, 201).

        The server contract requires ``created_by_user_id`` from the caller and
        derives ``tenant_id`` from the authenticated admin. Sent once: a
        transport timeout leaves the outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _required_text(description, "description")
        if parent_department_id is not None:
            body["parent_department_id"] = _required_text(parent_department_id, "parent_department_id")
        if key is not None:
            body["key"] = _required_text(key, "key")
        if required_eval_suite_ids is not None:
            body["evaluation"] = {"required_eval_suite_ids": _suite_ids(required_eval_suite_ids)}
        return self._write(self._client.post("/departments", json=body))

    def update(
        self,
        department_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
        parent_department_id: object = _UNSET,
        key: object = _UNSET,
        required_eval_suite_ids: object = _UNSET,
    ) -> Department:
        """Partially update one department (``PUT /departments/{id}``).

        Only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it.
        Sent once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        department_id = _path_id(department_id, "department_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = None if description is None else _required_text(description, "description")
        if parent_department_id is not _UNSET:
            body["parent_department_id"] = (
                None if parent_department_id is None else _required_text(parent_department_id, "parent_department_id")
            )
        if key is not _UNSET:
            body["key"] = None if key is None else _required_text(key, "key")
        if required_eval_suite_ids is not _UNSET:
            body["evaluation"] = {"required_eval_suite_ids": _suite_ids(required_eval_suite_ids)}
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/departments/{department_id}", json=body))

    def activate(self, department_id: str) -> Department:
        """Mark one department active (``POST /departments/{id}/activate``). Sent once."""
        from ..ams_admin import _path_id

        return self._write(self._client.post(f"/departments/{_path_id(department_id, 'department_id')}/activate"))

    def deactivate(self, department_id: str) -> Department:
        """Mark one department inactive (``POST /departments/{id}/deactivate``). Sent once."""
        from ..ams_admin import _path_id

        return self._write(self._client.post(f"/departments/{_path_id(department_id, 'department_id')}/deactivate"))

    def delete(self, department_id: str) -> None:
        """Delete one department (``DELETE /departments/{id}``, 204, no body). Sent once."""
        from ..ams_admin import _path_id

        value = self._client.delete(f"/departments/{_path_id(department_id, 'department_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted department")
