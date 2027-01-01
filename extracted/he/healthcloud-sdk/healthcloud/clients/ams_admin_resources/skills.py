"""Typed AMS skill catalog reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Skill

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_UNSET = object()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


def _tool_ids(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)) or not all(isinstance(item, str) and item.strip() for item in value):
        raise ValueError("tool_ids must be a list of nonblank strings")
    return [item for item in value if isinstance(item, str)]


class SkillsResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Skill]:
        value = self._client.get("/skills")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of skill objects")
        return [Skill.model_validate(item) for item in value]

    def get(self, skill_id: str) -> Skill | None:
        from ..ams_admin import _path_id

        value = self._client.get(f"/skills/{_path_id(skill_id, 'skill_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a skill object")
        return Skill.model_validate(value)

    def _write(self, value: object) -> Skill:
        if not isinstance(value, dict):
            raise ValueError("expected a skill object")
        return Skill.model_validate(value)

    def create(
        self,
        *,
        name: str,
        created_by_user_id: str,
        description: str | None = None,
        tool_ids: list[str] | tuple[str, ...] | None = None,
    ) -> Skill:
        """Create one skill (``POST /skills``, 201).

        The server contract requires ``created_by_user_id`` from the caller;
        ``tenant_id`` is derived from the authenticated admin. The server does not
        validate that ``tool_ids`` reference real tools. Sent once: a transport
        timeout leaves the outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _required_text(description, "description")
        if tool_ids is not None:
            body["tool_ids"] = _tool_ids(tool_ids)
        return self._write(self._client.post("/skills", json=body))

    def update(
        self,
        skill_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
        tool_ids: object = _UNSET,
    ) -> Skill:
        """Partially update one skill (``PUT /skills/{id}``, 200).

        Only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it and
        ``tool_ids=[]`` to clear the tool list. Sent once: a transport timeout
        leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        skill_id = _path_id(skill_id, "skill_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = None if description is None else _required_text(description, "description")
        if tool_ids is not _UNSET:
            body["tool_ids"] = _tool_ids(tool_ids)
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/skills/{skill_id}", json=body))

    def delete(self, skill_id: str) -> None:
        """Delete one skill (``DELETE /skills/{id}``, 204, no body).

        The server refuses with 409 while AI agents reference the skill via
        ``skill_ids``. Sent once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        value = self._client.delete(f"/skills/{_path_id(skill_id, 'skill_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted skill")
