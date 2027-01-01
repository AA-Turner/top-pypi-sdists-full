"""Apps inside projects: list, register, generate, remove, sync and inspect the platform's clone."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from action_platform.core import project_types
from action_platform.core.exception import ActionPlatformError
from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import DESTRUCTIVE, REACHES_OUT, READ_ONLY, tool
from action_platform.mcp.tools.remote.common import (
    AppId,
    OrgId,
    ProjectId,
    app_in_project,
    org_of,
    project_of,
)
from action_platform.mcp.tools.remote.pending import hide
from action_platform.remote.resources import IdentityClient, ProjectsClient


class Client(IdentityClient, ProjectsClient):
    """The clients these tools call: identity, projects."""


def register(mcp: Any, remote: Client) -> None:
    @tool(mcp, operation("apps", "list"), annotations=READ_ONLY)
    def list_apps(organization: OrgId = None) -> list[schemas.AppRow]:
        """Apps the platform manages — one git repository each: id, name, url, branch, version and `status`: `creating` while apps_init still runs, `failed` with its `error` when the creation failed in the last day, else `ready`; `job` is the creation's job. A token that spans every organization lists them all unless `organization` narrows it."""
        return remote.apps(organization=organization)

    @tool(mcp, operation("apps", "add"), annotations=REACHES_OUT)
    def add_app(
        project: ProjectId,
        url: Annotated[str, Field(description="Git url; the platform clones it")],
        install_type: Annotated[
            str | None,
            Field(
                description=f"{project_types.names()}: the type of the app, with the platform's files (code quality, CI, hooks) added to the clone as pending changes"
            ),
        ] = None,
        install_ci: Annotated[
            str | None,
            Field(
                description="github, gitlab, jenkins, bitbucket, or none for no pipeline files; default the CI the repository already has, else the one of its remote"
            ),
        ] = None,
        install_language: Annotated[
            str | None,
            Field(
                description="With install_type: python, go, node, php, java, kotlin, rust, ruby, csharp, elixir, swift, scala, shell, or none for no quality config; default detected from the repository"
            ),
        ] = None,
        organization: OrgId = None,
    ) -> schemas.AppAdded:
        """Register a repository as an app inside a project on the platform.

        The platform keeps the app's configuration, which no file of the
        repository changes: the app starts as a web app with the language and CI
        found in the repository, and apps_configure edits it. Pass install_type to
        choose the type and to have the platform's files added to the clone, then commit
        them with branches_commit (branch + pull request).
        The answer carries `registry_id`: the id the other app tools take,
        and after an install `report`: the CI chosen, the CIs found in the
        repository, warnings, and the stages to paste into a kept Jenkinsfile.
        The app gets its first scopes, dev and prod. `integration` lists what is still missing; the app is not
        integrated until apps_check answers `integrated: true`.
        Needs project.manage.

        A deploy starts only when the platform dispatches the target's workflow (`workflow_dispatch`, inputs `version` and `registry`) on an existing release tag; a workflow triggered by `release: published` or `push: tags` starts a deploy by creating a release and breaks the rule.
        """
        install = {"type": install_type, "ci": install_ci} if install_type else None

        if install is not None and install_language:
            install["language"] = install_language

        row = project_of(remote, project, organization)

        return remote.add_app(row.id, url, install, org_of(row))

    @tool(
        mcp,
        operation("apps", "remove"),
        annotations=DESTRUCTIVE,
    )
    def remove_app(
        id: AppId,
        repository: Annotated[
            bool,
            Field(
                description="Also delete the repository on the code host — irreversible; only with an explicit yes from the user"
            ),
        ] = False,
        dry_run: Annotated[
            bool,
            Field(
                description="true (default) lists what removing loses, the app's configuration included; false removes, only after the user's yes"
            ),
        ] = True,
    ) -> schemas.Removed | schemas.AppRemoval:
        """Remove an app from its project and drop the platform's clone. The repository on the code host stays unless `repository` is true.

        The dry run (default) lists what goes with the app: its scopes,
        deployments, readiness checks, vulnerability scans, jobs and logs, CI
        link, code host, protection and adoption state. `open_sessions` counts
        the app's open agent sessions: they stay readable, recordable and
        closable after the removal, marked `app_removed`. The
        configuration goes with the app too: the platform keeps the only copy,
        so read it with apps_manifest first when it matters. To keep all of it
        while reorganizing, use apps_move instead.
        Needs project.manage.
        """
        project, app = app_in_project(remote, id)

        if dry_run:
            return remote.removal(project.id, app.id, org_of(project))

        return remote.remove_app(project.id, app.id, repository, org_of(project))

    @tool(mcp, operation("apps", "archive"), annotations=REACHES_OUT)
    def archive_app(
        id: AppId,
        archived: Annotated[
            bool, Field(description="true archives the app, false reactivates it")
        ] = True,
    ) -> schemas.AppRef:
        """Archive one app, or reactivate it (needs project.manage). Archived, it leaves insights, delivery, risk and readiness totals, security counts and scans, scheduled jobs and CI-driven actions; its history stays and projects_list shows it with archived=include or only."""
        project, app = app_in_project(remote, id, archived="include")

        return remote.archive_app(project.id, app.id, archived, org_of(project))

    @tool(mcp, operation("apps", "move"), annotations=REACHES_OUT)
    def move_app(
        project: Annotated[
            str,
            Field(
                description="Target project id or slug from projects_list, in the app's organization"
            ),
        ],
        id: Annotated[
            str | None, Field(description="App id from apps_list; or pass `ids`")
        ] = None,
        ids: Annotated[
            list[str] | None,
            Field(description="Several app ids from apps_list, moved all or none"),
        ] = None,
        dry_run: Annotated[
            bool,
            Field(
                description="true (default) shows what moves where; false moves, after the user's yes"
            ),
        ] = True,
    ) -> schemas.AppsMoved:
        """Move one app (`id`) or several (`ids`) into another project of the same organization without losing anything.

        Only the project changes: the app id, registry id, scopes, deployments,
        releases, readiness, jobs and logs, vulnerability scans, CI link, code
        host, protection, adoption state and pending edits stay. Nothing is
        cloned. Needs project.manage on the
        source and the target project; the move is recorded in the app's
        activity. Callers who do not see the target project lose sight of the app.
        """
        wanted = [*([id] if id else []), *(ids or [])]

        if not wanted:
            raise ActionPlatformError("pass `id` or `ids`: apps_list shows them")

        return remote.move_apps(wanted, project, dry_run)

    @tool(
        mcp,
        operation("projects", "delete"),
        annotations=DESTRUCTIVE,
    )
    def delete_project(
        project: ProjectId,
        repositories: Annotated[
            bool,
            Field(
                description="Also delete every app's repository on the code host — irreversible; only with an explicit yes from the user"
            ),
        ] = False,
        cloud: Annotated[
            bool,
            Field(
                description="Tear every app's deploy stacks down on the platform's worker before the project leaves it; needs app.release. Without it the stacks stay in place"
            ),
        ] = False,
        dry_run: Annotated[
            bool,
            Field(
                description="true (default) lists what removing loses and which apps have a deploy target; false removes, only after the user's yes"
            ),
        ] = True,
        organization: OrgId = None,
    ) -> schemas.Removed | schemas.ProjectRemoval | schemas.Pending:
        """Delete a project and remove its apps from the platform. Repositories on the code host stay unless `repositories` is true. Needs project.manage.

        The dry run (default) lists what goes with the project: each app's
        scopes, deployments and the rest of apps_remove's list, `with_deploy_target`
        (the apps whose deployed stacks may still run and bill) and the
        `repositories` that `repositories` would delete. Removing without
        `cloud` leaves those stacks in place and says so in `warnings`; with
        `cloud` the platform tears them down first. With `cloud` or
        `repositories` the work runs as a job that is followed until it ends:
        the answer lists the apps `removed`, the `repositories` deleted and
        the apps that `failed` with why, kept with the project so the call
        can be repeated, or `Pending` while it still runs.
        """
        row = project_of(remote, project, organization)

        if dry_run:
            return remote.project_removal(row.id, org_of(row))

        return hide(
            remote.delete_project(row.id, repositories, org_of(row), cloud=cloud),
            "projects_list shows whether the project is gone",
        )

    @tool(mcp, operation("apps", "sync"), annotations=REACHES_OUT)
    def sync_app(
        id: AppId,
        reset: Annotated[
            bool,
            Field(
                description="Drop the app's pending edits in the clone; the configuration the platform keeps stays as it is"
            ),
        ] = False,
    ) -> schemas.AppEntry | schemas.Pending:
        """git fetch + fast-forward the platform's clone. Run before auditing or releasing. It runs on the platform's worker and is followed until it ends; one still running after 15 minutes answers its `status`, and apps_get shows the clone once it is current. A repository renamed or transferred on the code host moves the app's url and source_host.repo to its current name, the app's id and history kept, and a default branch changed on the host becomes the app's. A sync takes no configuration from the repository, whatever its files say: the platform keeps it, and apps_configure changes it. Needs app.sync."""
        return hide(
            remote.sync_app(id, reset=reset),
            "apps_get shows the clone once it is current",
        )

    @tool(mcp, operation("apps", "get"), annotations=READ_ONLY)
    def app_info(id: AppId) -> schemas.AppDetail:
        """The configuration the platform keeps, current branch, latest tag and whether the clone is clean; `last_webhook_at` is when the code host last delivered an event the platform routed to this app."""
        return remote.app(id)

    @tool(mcp, operation("apps", "check"), annotations=READ_ONLY)
    def check_app(id: AppId) -> schemas.AppIntegration:
        """Whether an app is integrated under the platform's rules, piece by piece: code host, the configuration the platform keeps, release rules, scopes, deploy targets, CI, branch protection, agent rules, a published release and a deployment. `integrated` is true only when nothing is missing and every piece could be read; until then the app is not integrated, whatever was installed, and each missing piece names in `tool` and `fix` what supplies it. Call it at the end of every add, init, import or adoption and answer with its result."""
        project, app = app_in_project(remote, id)

        return remote.integration(project.id, app.id, org_of(project))

    @tool(
        mcp,
        operation("apps", "prompt"),
        annotations=READ_ONLY,
    )
    def app_context_prompt(id: AppId) -> str:
        """The Markdown brief that readies any coding agent to work on the app: repository, default and integration branches, language, type and template, scopes with the version running in each, deploy targets, CI link, the platform's git-flow rules, open vulnerabilities (counts), the latest releases and deployments, and which tools to start with. Same data as the app overview; paste it into any agent terminal or follow it yourself."""
        project, app = app_in_project(remote, id)

        return remote.app_context_prompt(project.id, app.id, org_of(project))

    @tool(mcp, operation("apps", "init"), annotations=REACHES_OUT)
    def init_app(
        project: ProjectId,
        type: Annotated[
            str,
            Field(
                description=f"{project_types.names()}, or another type templates_list offers"
            ),
        ],
        name: Annotated[str, Field(description="Human name; the slug is derived")],
        stack: Annotated[
            str | None,
            Field(
                description="Stack of the template, such as python or node; templates_list shows them"
            ),
        ] = None,
        template: Annotated[
            str | None, Field(description="Template of the stack; omit for the default")
        ] = None,
        ci: Annotated[
            str, Field(description="github, gitlab, jenkins or bitbucket")
        ] = "github",
        cloud: Annotated[
            str | None,
            Field(
                description="Deploy overlay to apply, such as aws/lambda; omit for none"
            ),
        ] = None,
        source: Annotated[
            str | None,
            Field(
                description="Name of a custom template repository from templates_list; default official"
            ),
        ] = None,
        private: Annotated[
            bool,
            Field(
                description="false makes the repository public; only on the user's word"
            ),
        ] = True,
        license: Annotated[
            str,
            Field(description="mit, apache-2.0 or none (no LICENSE); ask the user"),
        ] = "none",
        owner: Annotated[
            str | None,
            Field(
                description="Account or organization on the code host that owns the new repository; default the host's default owner"
            ),
        ] = None,
        host: Annotated[
            str | None,
            Field(
                description="Code host id or name from list_hosts that creates the repository; default the organization's only host, the one whose default owner is `owner`, or the only one of the kind `ci` names"
            ),
        ] = None,
        organization: OrgId = None,
    ) -> schemas.Initialized | schemas.Pending:
        """Generate a new app inside a project from a template: the repository is created on the code host attached to the organization and pushed right away — confirm with the user first. It runs on the platform's worker and is followed until it ends: an error is the reason the creation failed, and one still running after 15 minutes answers its `status`. Calling again with the same parameters while it runs follows the same creation, never a second one. A code host that limits requests is waited for. The app gets its first scopes (the ones the template declares, else dev and prod) and `integration` lists what is still missing: it is not integrated until apps_check answers `integrated: true`. A deploy starts only when the platform dispatches the target's workflow (`workflow_dispatch`, inputs `version` and `registry`) on an existing release tag; a workflow triggered by `release: published` or `push: tags` starts a deploy by creating a release and breaks the rule. Needs project.manage."""
        row = project_of(remote, project, organization)
        source_host = source_host_of(remote, row, host, owner, ci)

        answer = remote.init(
            row.id,
            {
                "source_host_id": source_host,
                "type": type,
                "stack": stack,
                "template": template,
                "name": name,
                "ci": ci,
                "cloud": cloud,
                "template_source": source,
                "github_owner": owner,
                "push": True,
                "private": private,
                "license": license,
            },
            org_of(row),
        )

        return hide(answer, "apps_list shows the app once it is created")


def source_host_of(
    remote: Client,
    project: schemas.ProjectRow,
    host: str | None,
    owner: str | None,
    ci: str | None = None,
) -> str:
    hosts = remote.hosts(organization=org_of(project))

    if host:
        match = [h for h in hosts if host in (h.id, h.name)]
    elif len(hosts) == 1:
        match = hosts
    else:
        match = [h for h in hosts if owner and h.default_owner == owner] or [
            h for h in hosts if ci and h.kind == ci
        ]

    if len(match) != 1:
        names = ", ".join(f"{h.name} ({h.id})" for h in hosts) or "none"
        raise ActionPlatformError(
            f"pick the code host that creates the repository with `host`: {names}"
        )

    return match[0].id
