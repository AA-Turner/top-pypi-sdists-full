"""Read-only utility-agent run (invocation) reads using the owning AMS transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AgentInvocation, AgentRun, InvocationMetrics

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient

# The server's own defaults on both run routes (``agents.py`` list and the
# utility-execution get): an omitted limit is a real, truncating page.
RUN_LIMIT_DEFAULT = 100
# The metrics route's own bounds (``utility_execution.py:get_metrics``):
# ``days: int = Query(30, ge=1, le=365)``.
METRICS_DAYS_DEFAULT = 30
METRICS_DAYS_MAX = 365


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


class RunsResource:
    """The run reads the served routes expose.

    Every route here is agent-scoped and read-only. ``patient_id`` is
    deliberately not a parameter: patient-scoped reads stay out of this surface.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(
        self,
        agent_id: str,
        *,
        status: str | None = None,
        limit: int = RUN_LIMIT_DEFAULT,
        offset: int = 0,
    ) -> list[AgentRun]:
        """List an agent's runs (``GET /agents/{agent_id}/invocations``).

        The served answer is a bare list: no ``total``/``limit``/``offset``
        envelope, so the caller echoes the page it asked for itself. Rows carry
        the server-built ``UtilityAgentRunResponse`` shape.
        """

        limit = _page_number(limit, "limit", minimum=1)
        offset = _page_number(offset, "offset", minimum=0)
        params: dict[str, object] = {"limit": limit, "offset": offset}
        if status is not None:
            params["status"] = _filter_text(status, "status")
        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/invocations",
            params=params,
        )
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of run objects")
        return [AgentRun.model_validate(item) for item in value]

    def get(self, agent_id: str, invocation_id: str) -> AgentInvocation | None:
        """Read one run, or ``None`` when the server answers with no record.

        The transport returns ``None`` for any response without content, so a
        200 with a null/empty body is indistinguishable from a 204 here. That
        answer means "no such record" on this build, so it is returned as
        ``None`` for the caller to classify as ``not_found`` rather than raised
        as a bad response.
        """

        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/invocations/{_identifier(invocation_id, 'invocation_id')}"
        )
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected an invocation object")
        return AgentInvocation.model_validate(value)

    def metrics(self, agent_id: str, *, days: int = METRICS_DAYS_DEFAULT) -> InvocationMetrics:
        """Read one agent's run aggregates (``GET /agents/{agent_id}/metrics``).

        ``days`` is the server's own bounded window (``Query(30, ge=1, le=365)``)
        and is checked here too, so an out-of-range window is refused locally
        instead of being answered with a 422.

        The route checks the caller's tenant but **not** the agent: the service
        always returns an aggregate row, so an unknown or foreign agent ID is a
        200 of zeros. There is no reachable 404 on this route and this method
        never invents one.
        """

        days = _page_number(days, "days", minimum=1)
        if days > METRICS_DAYS_MAX:
            raise ValueError(f"days must be an integer <= {METRICS_DAYS_MAX}")
        value = self._client.get(
            f"/agents/{_identifier(agent_id, 'agent_id')}/metrics",
            params={"days": days},
        )
        if not isinstance(value, dict):
            raise ValueError("expected an invocation metrics object")
        return InvocationMetrics.model_validate(value)
