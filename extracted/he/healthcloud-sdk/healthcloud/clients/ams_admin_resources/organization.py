"""Read-only organization hierarchy using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import OrgChart

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class OrganizationResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def get_hierarchy(self) -> OrgChart:
        value = self._client.get("/analytics/org-chart")
        if not isinstance(value, dict):
            raise ValueError("expected an organization hierarchy object")
        return OrgChart.model_validate(value)
