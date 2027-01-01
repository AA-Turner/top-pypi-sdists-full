"""Reads of the CI an app's pipeline runs on, shared by the CLI and the MCP tools."""

from __future__ import annotations

from action_platform.core.exception import ActionPlatformError
from action_platform.remote import schemas
from action_platform.remote.catalog import find_app, org_of
from action_platform.remote.resources import IdentityClient, ReleasesClient


class Client(IdentityClient, ReleasesClient):
    """The clients these reads call: identity, releases."""


def latest_failed(remote: Client, id: str, job: str, to: str) -> tuple[int, str]:
    """The number and pipeline of the app's latest failed run; an error says there is none `to` read or fix."""
    project, app = find_app(remote, id)
    failed = remote.ci_pipelines(
        project.id, app.id, job or None, "failure", 1, org_of(project)
    ).runs

    if not failed:
        raise ActionPlatformError(f"the app's CI has no failed run to {to}")

    return failed[0].number, failed[0].job


def run_log(
    remote: Client,
    id: str,
    number: int | None = None,
    job: str = "",
    start: int = 0,
    node: str | None = None,
    tail: bool = False,
    limit: int | None = None,
) -> schemas.CiLogChunk:
    """One window of a run's log, or its end with `tail`; the latest failed run's when `number` is None."""
    project, app = find_app(remote, id)
    organization = org_of(project)

    if number is None:
        number, job = latest_failed(remote, id, job, "read")

    return remote.ci_log(
        project.id, app.id, number, job, start, node, organization, tail, limit
    )


def pipeline_run(
    remote: Client, id: str, number: int | None = None, job: str = ""
) -> schemas.CiRunDetail:
    """One run's status, stages and why it waits; the latest run of `job` when `number` is None."""
    project, app = find_app(remote, id)
    organization = org_of(project)

    if number is None:
        latest = remote.ci_pipelines(
            project.id, app.id, job or None, None, 1, organization
        ).runs

        if not latest:
            raise ActionPlatformError("the app's CI has no run to read")

        number, job = latest[0].number, latest[0].job

    return remote.ci_run(project.id, app.id, number, job, organization)


def pipeline_queue(remote: Client, id: str) -> schemas.CiHostActivity:
    """The queue and executors of the CI server the app is linked to."""
    project, app = find_app(remote, id)

    return remote.ci_queue(project.id, app.id, org_of(project))
