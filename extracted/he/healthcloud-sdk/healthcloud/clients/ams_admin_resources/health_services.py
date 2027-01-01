"""Typed AMS health-service catalog reads and send-once writes."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import HealthService

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_UNSET = object()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


class HealthServicesResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[HealthService]:
        value = self._client.get("/health-services")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of health-service objects")
        return [HealthService.model_validate(item) for item in value]

    def get(self, service_id: str) -> HealthService | None:
        """Read one health service, or ``None`` when the server answers with no record.

        The transport returns ``None`` for any response without content, so a 200
        with a null/empty body is indistinguishable from a 204 here. That answer
        means "no such record" on this build, so it is returned as ``None`` for the
        caller to classify as ``not_found`` rather than raised as a bad response.
        """
        from ..ams_admin import _path_id

        if not isinstance(service_id, str):
            raise ValueError("service_id must be a string")
        value = self._client.get(f"/health-services/{_path_id(service_id, 'service_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a health-service object")
        return HealthService.model_validate(value)

    def _write(self, value: object) -> HealthService:
        if not isinstance(value, dict):
            raise ValueError("expected a health-service object")
        return HealthService.model_validate(value)

    def create(
        self,
        *,
        name: str,
        created_by_user_id: str,
        description: str | None = None,
    ) -> HealthService:
        """Create one health service (``POST /health-services``, 201).

        ``HealthServiceCreate`` requires ``name`` and ``created_by_user_id`` and
        the route overwrites the body's ``tenant_id`` with the authenticated
        admin's tenant before the INSERT, so ``tenant_id`` is never sent. Sent
        once: a transport timeout leaves the outcome unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
        }
        if description is not None:
            body["description"] = _required_text(description, "description")
        return self._write(self._client.post("/health-services", json=body))

    def update(
        self,
        service_id: str,
        *,
        name: object = _UNSET,
        description: object = _UNSET,
    ) -> HealthService:
        """Partially update one health service (``PUT /health-services/{id}``, 200).

        ``HealthServiceUpdate`` declares only ``name`` and ``description``, and
        only the fields explicitly passed are sent (the server applies
        ``exclude_unset`` semantics); pass ``description=None`` to clear it. The
        route reads the row tenant-scoped first, so an unknown or foreign id is a
        404 rather than an update. Sent once: a transport timeout leaves the
        outcome unknown.
        """
        from ..ams_admin import _path_id

        service_id = _path_id(service_id, "service_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if description is not _UNSET:
            body["description"] = None if description is None else _required_text(description, "description")
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/health-services/{service_id}", json=body))

    def delete(self, service_id: str) -> None:
        """Delete one health service (``DELETE /health-services/{id}``, 204, no body).

        The route deletes only a row that its own tenant-scoped read found, so an
        unknown or foreign id is a 404 and nothing is deleted. No guard refuses
        the delete: the database clears ``ai_agents.health_service_id`` for every
        agent that referenced the row (``fk_ai_agents_health_service`` is
        ``ON DELETE SET NULL``), and those bindings are not rebound here. Sent
        once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        value = self._client.delete(f"/health-services/{_path_id(service_id, 'service_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted health service")
