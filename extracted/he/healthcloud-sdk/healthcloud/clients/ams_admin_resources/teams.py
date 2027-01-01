"""Typed AMS team reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Team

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


class TeamsResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Team]:
        value = self._client.get("/teams")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of team objects")
        return [Team.model_validate(item) for item in value]

    def get(self, team_id: str) -> Team:
        from ..ams_admin import _path_id

        value = self._client.get(f"/teams/{_path_id(team_id, 'team_id')}")
        if not isinstance(value, dict):
            raise ValueError("expected a team object")
        return Team.model_validate(value)

    def _write(self, value: object) -> Team:
        if not isinstance(value, dict):
            raise ValueError("expected a team object")
        return Team.model_validate(value)

    def create(
        self,
        *,
        name: str,
        department_id: str,
        created_by_user_id: str,
        description: str | None = None,
        key: str | None = None,
        required_eval_suite_ids: list[str] | tuple[str, ...] | None = None,
    ) -> Team:
        """Create one team (``POST /teams``, 201).

        The server contract requires ``department_id`` and
        ``created_by_user_id`` from the caller and derives ``tenant_id`` from
        the authenticated admin. Sent once: a transport timeout leaves the
        outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "department_id": _required_text(department_id, "department_id"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _required_text(description, "description")
        if key is not None:
            body["key"] = _required_text(key, "key")
        if required_eval_suite_ids is not None:
            body["evaluation"] = {"required_eval_suite_ids": _suite_ids(required_eval_suite_ids)}
        return self._write(self._client.post("/teams", json=body))

    def update(
        self,
        team_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
        key: object = _UNSET,
        required_eval_suite_ids: object = _UNSET,
    ) -> Team:
        """Partially update one team (``PUT /teams/{id}``, 200).

        Only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it.
        Sent once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        team_id = _path_id(team_id, "team_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = None if description is None else _required_text(description, "description")
        if key is not _UNSET:
            body["key"] = None if key is None else _required_text(key, "key")
        if required_eval_suite_ids is not _UNSET:
            body["evaluation"] = {"required_eval_suite_ids": _suite_ids(required_eval_suite_ids)}
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/teams/{team_id}", json=body))

    def delete(self, team_id: str) -> None:
        """Delete one team (``DELETE /teams/{id}``, 204, no body).

        The server refuses with 409 while AI agents reference the team. Sent
        once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        value = self._client.delete(f"/teams/{_path_id(team_id, 'team_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted team")
