"""Typed AMS agent-schedule reads and send-once writes.

Every route here is tenant-scoped by the server: the collection route filters on
the authenticated admin's tenant, and the three record routes read the row
tenant-scoped first, so an unknown id and another tenant's id are the same 404.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Schedule

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

_UNSET = object()


def _required_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


class SchedulesResource:
    """``/schedules`` CRUD, bounded to one schedule row at a time.

    ``active`` is intentionally absent from every signature. Schedule
    configuration and schedule enablement are separate operations on this
    server (nothing in this build ever fires a schedule), so a client that could
    set ``active`` here would be offering an execution edit through a
    configuration route.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Schedule]:
        """``GET /schedules`` — every schedule the server keeps for this tenant.

        The route takes **no** query parameters (no limit, offset or filter), so
        none are sent: the answer is a bare list in the server's own order.
        """
        value = self._client.get("/schedules")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of schedule objects")
        return [Schedule.model_validate(item) for item in value]

    def get(self, schedule_id: str) -> Schedule | None:
        """Read one schedule, or ``None`` when the server answers with no record.

        The transport returns ``None`` for any response without content, so a 200
        with a null/empty body is indistinguishable from a 204 here. That answer
        means "no such record" on this build, so it is returned as ``None`` for
        the caller to classify as ``not_found`` rather than raised as a bad
        response. The route compares the row's tenant after its read, so another
        tenant's id is the same 404 as an unknown one.
        """
        from ..ams_admin import _path_id

        if not isinstance(schedule_id, str):
            raise ValueError("schedule_id must be a string")
        value = self._client.get(f"/schedules/{_path_id(schedule_id, 'schedule_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a schedule object")
        return Schedule.model_validate(value)

    def _write(self, value: object) -> Schedule:
        if not isinstance(value, dict):
            raise ValueError("expected a schedule object")
        return Schedule.model_validate(value)

    def create(
        self,
        *,
        name: str,
        agent_id: str,
        cron_expression: str,
        created_by_user_id: str,
        tenant_id: str,
        description: str | None = None,
    ) -> Schedule:
        """Create one schedule (``POST /schedules``, 201).

        ``ScheduleCreate`` declares ``name``, ``agent_id``, ``cron_expression``,
        an optional ``description``, ``created_by_user_id`` **and a required**
        ``tenant_id``: the body schema is validated before the route body runs,
        so omitting ``tenant_id`` is a 422 even though the route then overwrites
        it with the authenticated admin's tenant. It is sent (unlike
        ``HealthServiceCreate``, whose ``tenant_id`` is optional) and the server
        still overwrites the value.

        The body schema has **no** ``active`` field: a client ``active`` would be
        silently dropped, so none is sent and the created row takes the server's
        default (``TRUE``) - which the returned row reports.

        The target agent must be a ``Utility`` or ``Phone`` agent; any other type
        is the server's own 422 (``{"detail": "<text>"}``), and an unknown agent
        id is a 404 naming ``AIAgent``. The agent lookup is **not** tenant-scoped
        on this build, so another tenant's agent id passes it: that is the
        server's gap, disclosed rather than re-implemented here.

        The answer is the inserted row (``INSERT ... RETURNING *``), so it is the
        authoritative readback. Sent once: a transport timeout leaves the outcome
        unknown.
        """
        body: dict = {
            "name": _required_text(name, "name"),
            "agent_id": _required_text(agent_id, "agent_id"),
            "cron_expression": _required_text(cron_expression, "cron_expression"),
            "created_by_user_id": _required_text(created_by_user_id, "created_by_user_id"),
            "tenant_id": _required_text(tenant_id, "tenant_id"),
        }
        if description is not None:
            body["description"] = _required_text(description, "description")
        return self._write(self._client.post("/schedules", json=body))

    def update(
        self,
        schedule_id: str,
        *,
        name: object = _UNSET,
        cron_expression: object = _UNSET,
        description: object = _UNSET,
    ) -> Schedule:
        """Partially update one schedule (``PUT /schedules/{id}``, 200).

        ``ScheduleUpdate`` declares ``name``, ``cron_expression``,
        ``description`` and ``active``; only the fields explicitly passed here are
        sent (the server applies ``exclude_unset`` semantics), and ``active`` is
        not among them for the reason in the class docstring. Pass
        ``description=None`` to clear it.

        ``ScheduleUpdate`` has **no** ``agent_id``: a schedule's target agent is
        fixed at creation and an extra key would be silently ignored, so this
        method cannot express one.

        The route reads the row tenant-scoped first, so an unknown or foreign id
        is a 404 rather than an update, and the answer is the updated row
        (``UPDATE ... RETURNING *``). Sent once: a transport timeout leaves the
        outcome unknown.
        """
        from ..ams_admin import _path_id

        if not isinstance(schedule_id, str):
            raise ValueError("schedule_id must be a string")
        schedule_id = _path_id(schedule_id, "schedule_id")
        body: dict = {}
        if name is not _UNSET:
            body["name"] = _required_text(name, "name")
        if cron_expression is not _UNSET:
            body["cron_expression"] = _required_text(cron_expression, "cron_expression")
        if description is not _UNSET:
            body["description"] = None if description is None else _required_text(description, "description")
        if not body:
            raise ValueError("at least one field to update is required")
        return self._write(self._client.put(f"/schedules/{schedule_id}", json=body))

    def delete(self, schedule_id: str) -> None:
        """Delete one schedule (``DELETE /schedules/{id}``, 204, no body).

        The route deletes only a row that its own tenant-scoped read found, so an
        unknown or foreign id is a 404 and nothing is deleted. No guard refuses
        the delete: the database clears ``triggered_by_schedule_id`` on any
        ``utility_agent_invocations`` row that referenced it
        (``migrations/041`` ``ON DELETE SET NULL``), and nothing rebinds them -
        though in this build no scheduler ever populates that column. The route's
        audit ``log_action`` runs **after** the delete, so a failure there leaves
        the row gone. Sent once: a transport timeout leaves the outcome unknown.
        """
        from ..ams_admin import _path_id

        if not isinstance(schedule_id, str):
            raise ValueError("schedule_id must be a string")
        value = self._client.delete(f"/schedules/{_path_id(schedule_id, 'schedule_id')}")
        if value is not None:
            raise ValueError("expected no response content for a deleted schedule")
