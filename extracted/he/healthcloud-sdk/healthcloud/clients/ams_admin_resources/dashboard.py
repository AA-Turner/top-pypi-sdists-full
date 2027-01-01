"""Read-only agents-dashboard analytics using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import AgentDashboardAnalytics

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class DashboardResource:
    """The agents dashboard read (``GET /analytics/agents-dashboard``)."""

    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def get(self) -> AgentDashboardAnalytics:
        """Read the four dashboard series.

        ``/analytics/org-chart`` is a different operation with its own resource and
        is not reachable from here.
        """

        value = self._client.get("/analytics/agents-dashboard")
        if not isinstance(value, dict):
            raise ValueError("expected an agents-dashboard object")
        return AgentDashboardAnalytics.model_validate(value)
