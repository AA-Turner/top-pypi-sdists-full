"""An app's domains: listed a page at a time, read, created, updated and deleted."""

from __future__ import annotations

from typing import Any

from action_platform.core.exception import ActionPlatformError
from action_platform.remote.resources.base import Resource, _as, _segment
from action_platform.remote.schemas import DomainConnections, DomainRow, Domains


class DomainsAPI(Resource):
    def domains(
        self, project_id: str, app_id: str, page: int = 1, per: int = 25
    ) -> Domains:
        return _as(
            Domains,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/domains",
                None,
                page=page,
                per=per,
            ),
        )

    def get_domain(self, project_id: str, app_id: str, domain_id: str) -> DomainRow:
        return _as(
            DomainRow,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/domains/{_segment(domain_id)}",
            ),
        )

    def find_domain(self, project_id: str, app_id: str, ref: str) -> DomainRow:
        """The app's domain whose id is `ref`, else the one domain with hostname `ref`; a hostname several domains share is refused with their ids."""
        rows: list[DomainRow] = []
        page = 1

        while True:
            found = self.domains(project_id, app_id, page, 100)
            rows += found.items

            if page * found.per >= found.total:
                break

            page += 1

        for row in rows:
            if row.id == ref:
                return row

        named = [row for row in rows if row.hostname == ref.lower()]

        if not named:
            raise ActionPlatformError(f"no domain {ref} in this app")

        if len(named) > 1:
            ids = ", ".join(f"{row.id} ({row.scope})" for row in named)

            raise ActionPlatformError(
                f"{len(named)} domains are {ref} ({ids}): pass the id"
            )

        return named[0]

    def create_domain(
        self,
        project_id: str,
        app_id: str,
        hostname: str,
        scope: str,
        criticality: str = "low",
        connection_id: str | None = None,
    ) -> DomainRow:
        body = {"hostname": hostname, "scope": scope, "criticality": criticality}

        if connection_id is not None:
            body["connection_id"] = connection_id

        return _as(
            DomainRow,
            self._call(
                "POST",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/domains",
                body,
            ),
        )

    def update_domain(
        self, project_id: str, app_id: str, domain_id: str, **fields: Any
    ) -> DomainRow:
        return _as(
            DomainRow,
            self._call(
                "PUT",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/domains/{_segment(domain_id)}",
                {k: v for k, v in fields.items() if v is not None},
            ),
        )

    def delete_domain(self, project_id: str, app_id: str, domain_id: str) -> None:
        self._call(
            "DELETE",
            f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/domains/{_segment(domain_id)}",
        )

    def domain_connections(self, organization: str | None = None) -> DomainConnections:
        return _as(
            DomainConnections,
            self._call("GET", "services/domains/connections", None, organization),
        )
