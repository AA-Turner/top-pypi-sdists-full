"""Read-only utility-agent action reads using the owning AMS transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AgentAction, AgentActionRow, AgentActionStatistics

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

# The server's own default on the action list route (``agents.py``).
ACTION_LIMIT_DEFAULT = 100


def _page_number(value: object, name: str, *, minimum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < minimum:
        raise ValueError(f"{name} must be an integer >= {minimum}")
    return value


def _filter_text(value: object, name: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonblank string")
    return value


def _identifier(value: object, name: str) -> str:
    """Refuse a non-string ID before the path template quotes it."""

    from ..ams_admin import _path_id

    if not isinstance(value, str):
        raise ValueError(f"{name} must be a string")
    return _path_id(value, name)


class ActionsResource:
    """The action reads the served routes expose.

    All three routes are agent-scoped and read-only. ``patient_id`` is
    deliberately not a parameter (patient-scoped reads stay out), and no
    acknowledge/archive/status write exists here.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(
        self,
        agent_id: str,
        *,
        invocation_id: str | None = None,
        severity: str | None = None,
        status: str | None = None,
        follow_up_required: bool | None = None,
        limit: int = ACTION_LIMIT_DEFAULT,
        offset: int = 0,
    ) -> list[AgentActionRow]:
        """List an agent's actions (``GET /agents/{agent_id}/actions``).

        The served answer is a bare list over a bounded twelve-column ``SELECT``:
        no ``total``/``limit``/``offset`` envelope, so the caller echoes its own
        page block.
        """

        limit = _page_number(limit, "limit", minimum=1)
        offset = _page_number(offset, "offset", minimum=0)
        params: dict[str, object] = {"limit": limit, "offset": offset}
        if invocation_id is not None:
            params["invocation_id"] = _filter_text(invocation_id, "invocation_id")
        if severity is not None:
            params["severity"] = _filter_text(severity, "severity")
        if status is not None:
            params["status"] = _filter_text(status, "status")
        if follow_up_required is not None:
            if not isinstance(follow_up_required, bool):
                raise ValueError("follow_up_required must be a boolean")
            params["follow_up_required"] = follow_up_required
        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/actions",
            params=params,
        )
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of action objects")
        return [AgentActionRow.model_validate(item) for item in value]

    def get(self, agent_id: str, action_id: str) -> AgentAction | None:
        """Read one action, or ``None`` when the server answers with no record.

        See :meth:`RunsResource.get` for why a body-less 2xx is ``None`` rather
        than a raise.
        """

        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/actions/{_identifier(action_id, 'action_id')}"
        )
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected an action object")
        return AgentAction.model_validate(value)

    def statistics(self, agent_id: str) -> AgentActionStatistics:
        """Read an agent's action counts (``GET /agents/{agent_id}/actions-statistics``).

        This route names no record, so an unreadable answer is a bad response
        (``ValueError`` -> ``validation``), never invented zero statistics.
        """

        value = self._client.get(f"/agents/{_identifier(agent_id, 'agent_id')}/actions-statistics")
        if not isinstance(value, dict):
            raise ValueError("expected an action statistics object")
        return AgentActionStatistics.model_validate(value)
