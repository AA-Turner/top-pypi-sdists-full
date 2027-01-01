"""Read-only agent-usage reporting using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AIAgentUsage, UsageAnalytics

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class UsageResource:
    """The three usage reads the served routes expose.

    Every route here is read-only and tenant-scoped by the token. ``POST /usage``
    is internal-only and deliberately has no method here.
    """

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self, *, agent_id: str | None = None) -> list[AIAgentUsage]:
        """List the tenant's usage records (``GET /usage``).

        ``agent_id`` is the route's own served filter; nothing else is invented.
        The served answer is a bare list: no ``total``/``limit``/``offset``
        envelope and no continuation token, so the caller echoes the count it got.
        """

        params: dict[str, object] = {}
        if agent_id is not None:
            if not isinstance(agent_id, str) or not agent_id.strip():
                raise ValueError("agent_id must be a nonblank string")
            if agent_id in {".", ".."}:
                raise ValueError("agent_id must not be a dot segment")
            params["agent_id"] = agent_id
        value = self._client.get("/usage", params=params or None)
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of usage objects")
        return [AIAgentUsage.model_validate(item) for item in value]

    def get(self, usage_id: str) -> AIAgentUsage | None:
        """Read one usage record, or ``None`` when the server answers with no record.

        ``GET /usage/{usage_id}`` really does 404: an unknown id raises
        ``NotFoundError("AIAgentUsage", usage_id)`` and another tenant's id raises
        the same. The transport returns ``None`` for any response without content,
        so a 200 with a null/empty body is returned as ``None`` for the caller to
        classify as ``not_found`` rather than raised as a bad response.
        """

        from ..ams_admin import _path_id

        if not isinstance(usage_id, str):
            raise ValueError("usage_id must be a string")
        value = self._client.get(f"/usage/{_path_id(usage_id, 'usage_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a usage object")
        return AIAgentUsage.model_validate(value)

    def analytics(self) -> UsageAnalytics:
        """Read the usage aggregates (``GET /usage/analytics``).

        The server registers this route before ``/usage/{usage_id}``, so it is not
        shadowed by the record read. The answer is three totals plus the
        ``by_agent``/``by_tenant`` breakdowns; nothing is recomputed here.
        """

        value = self._client.get("/usage/analytics")
        if not isinstance(value, dict):
            raise ValueError("expected a usage analytics object")
        return UsageAnalytics.model_validate(value)
