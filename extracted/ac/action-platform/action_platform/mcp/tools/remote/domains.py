"""An app's domains (`domains_*`): hostname, one of its scopes and a criticality, kept by hand (`manual`) or by the platform from each deploy's address (`automatic`, hostname and scope read-only, never deleted by hand). They live in the app's domains service (services_add domains)."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import Field

from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import DESTRUCTIVE, READ_ONLY, tool
from action_platform.mcp.tools.remote.common import AppId, OrgId, app_in_project
from action_platform.remote.resources import IdentityClient, ServicesClient


class Client(IdentityClient, ServicesClient):
    """The clients these tools call: identity, services."""


DomainRef = Annotated[
    str, Field(description="A domain id from domains_list, or its hostname")
]
Hostname = Annotated[str, Field(description="Hostname, such as api.example.com")]
Scope = Annotated[str, Field(description="A scope of the app (scopes_list)")]
Criticality = Literal["low", "medium", "high"]
ConnectionId = Annotated[
    str | None,
    Field(
        description="A domain connection id from domains_connections that keeps the DNS record; none uses the organization's default"
    ),
]


def register(mcp: Any, remote: Client) -> None:
    def placed(app: str) -> tuple[str, str]:
        project, ref = app_in_project(remote, app)

        return project.id, ref.id

    @tool(mcp, operation("domains", "list"), annotations=READ_ONLY)
    def domains_list(
        app: AppId,
        page: Annotated[int, Field(ge=1, description="Page to read")] = 1,
        per: Annotated[int, Field(ge=1, le=100, description="Domains per page")] = 25,
    ) -> schemas.Domains:
        """One page of the app's domains: hostname, scope, criticality and source (`manual` or `automatic`). Needs domains.view."""
        return remote.domains(*placed(app), page, per)

    @tool(mcp, operation("domains", "connections"), annotations=READ_ONLY)
    def domains_connections(organization: OrgId = None) -> schemas.DomainConnections:
        """The organization's domain connections (the default first, with the state of its last test, never a secret option) and the domain providers the installed plugins provide. The default keeps the DNS record of every manual domain in a zone it holds; `manual` keeps none. Needs connect.manage."""
        return remote.domain_connections(organization)

    @tool(mcp, operation("domains", "get"), annotations=READ_ONLY)
    def domains_get(app: AppId, domain: DomainRef) -> schemas.DomainRow:
        """One domain of the app: hostname, scope, criticality and source. Needs domains.view."""
        project_id, app_id = placed(app)

        return remote.find_domain(project_id, app_id, domain)

    @tool(mcp, operation("domains", "create"), annotations=DESTRUCTIVE)
    def domains_create(
        app: AppId,
        hostname: Hostname,
        scope: Scope,
        criticality: Annotated[
            Criticality, Field(description="low, medium or high, kept as given")
        ] = "low",
        connection_id: ConnectionId = None,
    ) -> schemas.DomainRow:
        """Add a manual domain to the app on one of its scopes, its DNS record kept through `connection_id` or the organization's default. An app and scope may hold several. Needs domains.write and the domains service on the app (services_add domains); a scope of criticality medium or above, the one named or another holding the hostname, also needs app.release."""
        return remote.create_domain(
            *placed(app), hostname, scope, criticality, connection_id
        )

    @tool(mcp, operation("domains", "update"), annotations=DESTRUCTIVE)
    def domains_update(
        app: AppId,
        domain: DomainRef,
        hostname: Annotated[
            str | None, Field(description="New hostname; none keeps it")
        ] = None,
        scope: Annotated[
            str | None, Field(description="New scope; none keeps it")
        ] = None,
        criticality: Annotated[
            Criticality | None, Field(description="New criticality; none keeps it")
        ] = None,
        connection_id: ConnectionId = None,
    ) -> schemas.DomainRow:
        """Change a domain's hostname, scope, criticality or the connection that keeps its DNS record: a new connection writes the record on its provider and never deletes the old provider's. An automatic domain refuses a new hostname or scope; its criticality may change. Needs domains.write, and needs domains.view to find it; a scope of criticality medium or above, the one it has or gets or another holding the hostname, also needs app.release."""
        project_id, app_id = placed(app)
        row = remote.find_domain(project_id, app_id, domain)

        return remote.update_domain(
            project_id,
            app_id,
            row.id,
            hostname=hostname,
            scope=scope,
            criticality=criticality,
            connection_id=connection_id,
        )

    @tool(mcp, operation("domains", "delete"), annotations=DESTRUCTIVE)
    def domains_delete(app: AppId, domain: DomainRef) -> schemas.DomainDeleted:
        """Delete a manual domain; an automatic one is refused and goes only when the domains service is removed. Needs domains.delete, and needs domains.view to find it. Ask the user first."""
        project_id, app_id = placed(app)
        row = remote.find_domain(project_id, app_id, domain)
        remote.delete_domain(project_id, app_id, row.id)

        return schemas.DomainDeleted(deleted=row.id)
