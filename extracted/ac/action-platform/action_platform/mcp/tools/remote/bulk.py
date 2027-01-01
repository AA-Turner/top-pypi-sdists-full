"""One action on several apps (`bulk_*`): each app is decided and answered on its own."""

from __future__ import annotations

import time
from typing import Annotated, Any, Literal

from pydantic import BaseModel, Field

from action_platform.core.exception import ActionPlatformError
from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import REACHES_OUT, tool
from action_platform.mcp.tools.remote.common import OrgId, SessionId, org_of, project_of
from action_platform.remote.resources import IdentityClient, PlatformClient
from action_platform.remote.schemas import BulkAnswer, BulkItem, Job

WAIT_SECONDS = 900.0
READ_SECONDS = 60.0
MAX_APPS = 50

DryRun = Annotated[
    bool, Field(description="true answers what each app would do and changes nothing")
]


class Client(IdentityClient, PlatformClient):
    """The clients these tools call: identity, platform."""


class PullRequestOf(BaseModel):
    app: str = Field(description="App id from apps_list")
    number: int = Field(description="The pull request number")
    session_id: SessionId = None


class ReleaseOf(BaseModel):
    app: str = Field(description="App id from apps_list")
    version: str = Field(description="The release tag, from releases_list")


def _row(item: BulkItem, **changes: Any) -> schemas.BulkApp:
    known = {
        "app": item.app,
        "name": item.name,
        "status": item.status,
        "approval": item.approval,
        "error": item.error,
    }

    return schemas.BulkApp(**{**known, **changes})


def _read(
    remote: Client, id: str, deadline: float
) -> tuple[Job | None, dict[str, Any]]:
    """Job `id` followed until `deadline`, read once in the `READ_SECONDS` after it and not at all later; without it, what to say of an app whose job could not be read."""
    left = deadline - time.monotonic()

    if left < -READ_SECONDS:
        return None, {
            "status": "unknown",
            "error": f"job {id} was not read: the platform took too long to answer",
        }

    try:
        return remote.wait_job(id, max(0.0, left)), {}
    except (ActionPlatformError, OSError) as e:
        return None, {"status": "unknown", "error": str(e)}


def _previewed(
    remote: Client, answer: BulkAnswer, deadline: float
) -> list[schemas.BulkApp]:
    """Every app of a dry run, once the job that runs them ended; an app the job has no answer for says how the job stands."""
    if not answer.job:
        return [_row(item) for item in answer.items]

    job, missing = _read(remote, answer.job, deadline)

    if job is not None:
        missing = (
            {"status": "failed", "ok": False, "error": job.error}
            if job.status == "failed"
            else {"status": job.status}
        )

    result = job.result if job is not None and isinstance(job.result, dict) else {}
    ran = {row["app_id"]: row for row in result.get("items") or []}

    return [
        _row(item)
        if item.status != "planned"
        else _ran(item, ran[item.app_id])
        if item.app_id in ran
        else _row(item, **missing)
        for item in answer.items
    ]


def _ran(item: BulkItem, found: dict[str, Any]) -> schemas.BulkApp:
    return _row(
        item, ok=found["ok"], result=found.get("result"), error=found.get("error")
    )


def _ended(remote: Client, item: BulkItem, deadline: float) -> schemas.BulkApp:
    if item.status != "queued" or not item.job:
        return _row(item)

    job, missing = _read(remote, item.job, deadline)

    if job is None:
        return _row(item, **missing)

    if job.status == "failed":
        return _row(item, status="failed", ok=False, error=job.error)

    if job.status != "done":
        return _row(item, status=job.status)

    held = job.result.get("approval") if isinstance(job.result, dict) else None

    if held:
        return _row(item, status="waiting_approval", approval=held, result=job.result)

    rows = job.result if isinstance(job.result, list) else [job.result]
    ok = all(r.get("ok", True) for r in rows if isinstance(r, dict))

    return _row(item, status="done" if ok else "failed", ok=ok, result=job.result)


def followed(remote: Client, answer: BulkAnswer) -> schemas.BulkOutcome:
    """The answer with what each app ended with, all of them followed for at most `WAIT_SECONDS`."""
    deadline = time.monotonic() + WAIT_SECONDS
    rows = (
        _previewed(remote, answer, deadline)
        if answer.dry_run
        else [_ended(remote, item, deadline) for item in answer.items]
    )

    return schemas.BulkOutcome(action=answer.action, dry_run=answer.dry_run, apps=rows)


def register(mcp: Any, remote: Client) -> None:
    @tool(mcp, operation("pull_requests", "merge", "bulk"), annotations=REACHES_OUT)
    def bulk_merge(
        pull_requests: Annotated[
            list[PullRequestOf],
            Field(
                min_length=1,
                max_length=MAX_APPS,
                description="One pull request per app, apps of one organization",
            ),
        ],
        dry_run: DryRun = True,
    ) -> schemas.BulkOutcome:
        """Merge one pull request in each of several apps, up to 50. Each app is decided on its own, exactly as pull_requests_merge decides it (role, CI, reviews, git-flow, approval policy), and one refused does not stop the others. A dry run by default: each app's `ok` and `result.problems` say what would happen; show them, then call again with dry_run=false. `status` is planned, done, failed, refused (`error` says why), waiting_approval (`approval`), queued or running when it goes on after 15 minutes, or unknown when its job could not be read (`error`): check the app before calling again. Needs app.release on each app."""
        return followed(
            remote,
            remote.bulk_merge(
                [p.model_dump(exclude_none=True) for p in pull_requests], dry_run
            ),
        )

    @tool(mcp, operation("releases", "create", "bulk"), annotations=REACHES_OUT)
    def bulk_release(
        apps: Annotated[
            list[str] | None,
            Field(
                max_length=MAX_APPS,
                description="App ids from apps_list, of one organization; or name `project`",
            ),
        ] = None,
        project: Annotated[
            str | None,
            Field(
                description="Project id or slug: every active app in it that you reach, the others left out; or name `apps`"
            ),
        ] = None,
        level: Annotated[
            Literal["patch", "minor", "major"], Field(description="The same for each")
        ] = "patch",
        branch: Annotated[
            str | None,
            Field(
                description="The branch each app releases from; stable versions come only from main/master"
            ),
        ] = None,
        dry_run: DryRun = True,
        organization: OrgId = None,
    ) -> schemas.BulkOutcome:
        """Cut a release of each of several apps, or of every active app you reach in a project, up to 50. Each app is decided on its own, exactly as releases_create decides it (role, approval policy, nothing new to release), and one refused does not stop the others. A dry run by default: each app's `result` has the next version and the changelog; show them, then call again with dry_run=false. `status` is planned, done, failed, refused (`error` says why), waiting_approval (`approval`), queued or running when it goes on after 15 minutes, or unknown when its job could not be read (`error`): check the app before calling again. A release never deploys. Needs app.release on each app."""
        if bool(apps) == bool(project):
            raise ActionPlatformError("name `apps` or `project`, one of the two")

        row = project_of(remote, project, organization) if project else None

        return followed(
            remote,
            remote.bulk_release(
                apps or [],
                row.id if row else None,
                level,
                branch,
                dry_run,
                org_of(row) if row else organization,
            ),
        )

    @tool(mcp, operation("deployments", "create", "bulk"), annotations=REACHES_OUT)
    def bulk_deploy(
        deployments: Annotated[
            list[ReleaseOf],
            Field(
                min_length=1,
                max_length=MAX_APPS,
                description="One tagged release per app, apps of one organization",
            ),
        ],
        scope: Annotated[
            str, Field(description="The scope each app deploys to (scopes_list)")
        ],
        reason: Annotated[
            str | None,
            Field(description="Why, for a hotfix deployed during a freeze"),
        ] = None,
        dry_run: DryRun = True,
    ) -> schemas.BulkOutcome:
        """Deploy a release of each of several apps to the scope of the same name, up to 50. Each app is decided on its own, exactly as deployments_create decides it (role, readiness, freezes, drift, approval policy), and one refused does not stop the others: it is not all or nothing, and no order between apps is kept. A dry run by default: show each app's `result`, then call again with dry_run=false. `status` is planned, done, failed, refused (`error` says why), waiting_approval (`approval`), queued or running when it goes on after 15 minutes, or unknown when its job could not be read (`error`): check the app before calling again; deployments_status shows an app's own. Needs app.release on each app."""
        return followed(
            remote,
            remote.bulk_deploy(
                [d.model_dump() for d in deployments], scope, reason, dry_run
            ),
        )
