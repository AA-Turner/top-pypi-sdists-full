"""An app's databases (`databases_*`): one Postgres database per scope, on a database connection of the organization, handed to every deploy of the scope as DATABASE_URL. They live in the app's database service (databases_enable). No answer carries a password."""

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


DatabaseRef = Annotated[
    str, Field(description="A database id from databases_list, its name or its scope")
]
Page = Annotated[int, Field(ge=1, description="Page to read")]


def register(mcp: Any, remote: Client) -> None:
    def placed(app: str) -> tuple[str, str]:
        project, ref = app_in_project(remote, app)

        return project.id, ref.id

    @tool(mcp, operation("databases", "enable"), annotations=DESTRUCTIVE)
    def databases_enable(app: AppId) -> schemas.AppServiceRow:
        """Enable the database service on the app; enabling it again answers what is there. From then on a deploy to a scope with no database creates one on the default connection. Writes nothing to the repository. Needs app.configure."""
        return remote.enable_databases(*placed(app))

    @tool(mcp, operation("databases", "list"), annotations=READ_ONLY)
    def databases_list(
        app: AppId,
        page: Page = 1,
        per: Annotated[int, Field(ge=1, le=100, description="Databases per page")] = 25,
    ) -> schemas.Databases:
        """One page of the app's databases: scope, name, engine, provider, host and state (`pending`, `ready` or `error`). Never a password. Needs database.view."""
        return remote.databases(*placed(app), page, per)

    @tool(mcp, operation("databases", "get"), annotations=READ_ONLY)
    def databases_get(app: AppId, database: DatabaseRef) -> schemas.DatabaseRow:
        """One database of the app; one still `pending` is asked of its provider first. Never a password. Needs database.view."""
        project_id, app_id = placed(app)
        row = remote.find_database(project_id, app_id, database)

        return remote.get_database(project_id, app_id, row.id)

    @tool(mcp, operation("databases", "providers"), annotations=READ_ONLY)
    def databases_providers(
        app: AppId,
        page: Page = 1,
        per: Annotated[
            int, Field(ge=1, le=100, description="Connections per page")
        ] = 100,
    ) -> schemas.DatabaseOptions:
        """The database connections a database of this app can be created on: id, plugin, name, default and state, the access modes it offers and what it asks per database with each default, never a credential. Needs database.write."""
        return remote.database_providers(*placed(app), page, per)

    @tool(mcp, operation("databases", "connections"), annotations=READ_ONLY)
    def databases_connections(
        organization: OrgId = None,
    ) -> schemas.DatabaseConnections:
        """The organization's database connections (the default first, with the state of its last test, never a secret option) and the database providers the installed plugins provide. Needs connect.manage."""
        return remote.database_connections(organization)

    @tool(mcp, operation("databases", "create"), annotations=DESTRUCTIVE)
    def databases_create(
        app: AppId,
        scope: Annotated[str, Field(description="A scope of the app (scopes_list)")],
        connection_id: Annotated[
            str | None,
            Field(
                description="A database connection id from databases_providers; none uses the organization's default"
            ),
        ] = None,
        access: Annotated[
            Literal["public", "private"] | None,
            Field(
                description="How the app reaches it, one of the connection's `access` in databases_providers; none uses the one the scope's deploy targets reach (`scopes` there)"
            ),
        ] = None,
        options: Annotated[
            dict[str, str] | None,
            Field(
                description="Region, size and the like, by key: the connection's `options` in databases_providers, plus its `private_options` for a private database. All optional"
            ),
        ] = None,
    ) -> schemas.DatabaseRow:
        """Create the scope's database. It answers `pending` while the provider creates it and `error`, with the reason, when it could not. A scope has one database; its provider, access and options cannot change. Needs database.write and the database service on the app (databases_enable); a scope of criticality medium or above also needs app.release."""
        return remote.create_database(
            *placed(app), scope, connection_id, access, options
        )

    @tool(mcp, operation("databases", "delete"), annotations=DESTRUCTIVE)
    def databases_delete(
        app: AppId,
        database: DatabaseRef,
        confirm: Annotated[
            str, Field(description="The database's name, required to delete it")
        ] = "",
        dry_run: Annotated[
            bool,
            Field(description="Only answer what would be deleted; false deletes it"),
        ] = True,
    ) -> schemas.DatabaseDeleted:
        """Delete a database and all its data on the provider; a dry run unless `dry_run=false`, which also needs `confirm` with its name. Refused while a deploy to its scope runs. Needs database.delete, and needs database.view to find it. Ask the user first."""
        project_id, app_id = placed(app)
        row = remote.find_database(project_id, app_id, database)

        if not dry_run:
            remote.delete_database(project_id, app_id, row.id, confirm)

        return schemas.DatabaseDeleted(
            id=row.id, name=row.name, scope=row.scope, deleted=not dry_run
        )
