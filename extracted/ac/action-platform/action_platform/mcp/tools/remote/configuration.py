"""An app's configuration on the platform, the deploy overlays and services in its clone, and the commit that keeps their files."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import REACHES_OUT, READ_ONLY, tool
from action_platform.mcp.tools.remote.common import AppId, SessionId, in_session
from action_platform.remote.resources import ProjectsClient


def register(mcp: Any, remote: ProjectsClient) -> None:
    @tool(
        mcp,
        operation("apps", "manifest"),
        annotations=READ_ONLY,
    )
    def read_configuration(id: AppId) -> schemas.Configuration:
        """The app's configuration, which the platform keeps and runs on, by table: `tables` holds project, source_host, release, build, deploy, checks, components, gitflow, services, links and the others the app has. Read it before apps_configure changes a table."""
        return remote.configuration(id)

    @tool(
        mcp,
        operation("apps", "configure"),
        annotations=REACHES_OUT,
    )
    def configure(
        id: AppId,
        tables: Annotated[
            dict[str, dict[str, Any] | None],
            Field(
                description='The tables to change by name, each whole as apps_manifest shows it, e.g. {"build": {"test": "pytest"}}; null removes a table, and the ones not named stay'
            ),
        ],
    ) -> schemas.Configuration:
        """Change the app's configuration: deploy targets, CI jobs, checks, components, git-flow, services, links and build commands. Each table named in `tables` is replaced whole, so start from what apps_manifest answers; the others stay. Saved on the platform and in effect at once, with no commit. Needs app.configure; adding, removing or editing a deploy target that serves a scope of criticality medium or above, or changing the runtime in project while one does, needs app.release."""
        return remote.configure(id, tables)

    @tool(
        mcp, operation("apps", "cloud"), aliases=("set_cloud",), annotations=REACHES_OUT
    )
    def set_cloud(
        id: AppId,
        target: Annotated[str, Field(description="aws/lambda, aws/amplify, docker")],
        source: Annotated[
            str | None,
            Field(
                description="Name of a custom template repository from templates_list; default official"
            ),
        ] = None,
    ) -> schemas.ConfigurationChanged:
        """Apply a deploy overlay: its [deploy] entry is saved on the platform and its files go to the clone, to commit afterwards with branches_commit. The target serves every scope, so an app with a scope of criticality medium or above needs app.release."""
        return remote.set_cloud(id, target, source)

    @tool(
        mcp,
        operation("services", "add"),
        aliases=("apps_service", "add_service"),
        annotations=REACHES_OUT,
    )
    def add_service(
        id: AppId,
        name: Annotated[str, Field(description="postgres, ...")],
        provider: Annotated[
            str | None,
            Field(
                description="Where the service runs: docker for local development, aws-rds or aws for AWS"
            ),
        ] = None,
        source: Annotated[
            str | None,
            Field(
                description="Name of a custom template repository from templates_list; default official"
            ),
        ] = None,
    ) -> schemas.ConfigurationChanged:
        """Record a service under [services] on the platform and add its services/<name>/ files to the clone, to commit afterwards with branches_commit; a service the platform runs (secrets, domains) has no files. Needs app.configure."""
        return remote.add_service(id, name, provider, source)

    @tool(
        mcp,
        operation("branches", "commit"),
        annotations=REACHES_OUT,
    )
    def commit_changes(
        id: AppId,
        message: Annotated[str, Field(description="Conventional Commit message")],
        branch_kind: Annotated[
            str | None,
            Field(
                description="With branch_code: commit on a new <kind>/<code> branch first"
            ),
        ] = None,
        branch_code: Annotated[
            str | None,
            Field(
                description="Issue or ticket code for the new branch, with branch_kind"
            ),
        ] = None,
        branch_slug: Annotated[
            str | None, Field(description="Optional words for the new branch name")
        ] = None,
        pull_request: Annotated[
            bool, Field(description="Push and open a pull request for the branch")
        ] = False,
        session_id: SessionId = None,
    ) -> schemas.Committed:
        """Commit the files apps_cloud or services_add changed in the clone; the configuration itself is saved on the platform and needs no commit.

        Protected branches (main, master, develop) refuse direct commits —
        pass branch_kind and branch_code to move the changes onto a new
        branch, and pull_request=true to open the PR in the same call.
        Needs app.configure.
        """
        branch = (
            {"kind": branch_kind, "code": branch_code, "slug": branch_slug}
            if branch_kind and branch_code
            else None
        )

        return remote.commit(
            id, message, True, branch, pull_request, **in_session(session_id)
        )
