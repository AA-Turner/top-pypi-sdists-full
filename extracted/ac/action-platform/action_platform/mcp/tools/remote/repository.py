"""An app's repository on its code host (`repository_*`): visibility, description, homepage and topics."""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import Field

from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import DESTRUCTIVE, READ_ONLY, tool
from action_platform.mcp.tools.remote.common import AppId, app_in_project, org_of
from action_platform.remote.resources import GovernanceClient, IdentityClient


class Client(GovernanceClient, IdentityClient):
    """The clients these tools call: governance, identity."""


def register(mcp: Any, remote: Client) -> None:
    @tool(mcp, operation("repository", "get"), annotations=READ_ONLY)
    def repository_get(app: AppId) -> schemas.Repository:
        """The app's repository on its code host as it is now: full name, visibility, description, homepage and topics; homepage or topics are null when the host has no such field."""
        project, ref = app_in_project(remote, app)

        return remote.repository(project.id, ref.id, org_of(project))

    @tool(mcp, operation("repository", "update"), annotations=DESTRUCTIVE)
    def repository_update(
        app: AppId,
        visibility: Annotated[
            Literal["public", "private", "internal"] | None,
            Field(description="Who can see the repository; needs confirm"),
        ] = None,
        description: Annotated[str | None, Field(description="Empty clears it")] = None,
        homepage: Annotated[
            str | None, Field(description="An http(s) URL; empty clears it")
        ] = None,
        topics: Annotated[
            list[str] | None,
            Field(description="Replaces every topic; lowercase, digits and hyphens"),
        ] = None,
        confirm: Annotated[
            str,
            Field(
                description="The repository's full name, required to change visibility"
            ),
        ] = "",
        dry_run: Annotated[
            bool,
            Field(description="Only answer what would change; false changes it"),
        ] = True,
    ) -> schemas.RepositoryUpdated | schemas.ApprovalHeld:
        """Change the repository's visibility, description, homepage or topics on the code host; what is left out stays. A dry run unless `dry_run=false`. Changing visibility also needs `confirm` with the repository's full name and can expose the code or drop branch protection: ask the user first. Needs app.configure, and project.manage for visibility. When the approval policy holds repository settings changes the answer is `approval` and `message`, and it happens once approved (deployments_approvals, deployments_decide)."""
        project, ref = app_in_project(remote, app)
        changes = {
            "visibility": visibility,
            "description": description,
            "homepage": homepage,
            "topics": topics,
        }

        return remote.update_repository(
            project.id, ref.id, changes, confirm, dry_run, org_of(project)
        )
