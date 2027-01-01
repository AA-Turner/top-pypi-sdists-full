"""Remote tool that stops a job of the platform's worker."""

from __future__ import annotations

from typing import Annotated, Any

from pydantic import Field

from action_platform.core.operations import operation
from action_platform.mcp import schemas
from action_platform.mcp.annotations import DESTRUCTIVE, tool
from action_platform.remote.resources import PlatformClient


def register(mcp: Any, remote: PlatformClient) -> None:
    @tool(mcp, operation("jobs", "cancel"), annotations=DESTRUCTIVE)
    def jobs_cancel(
        id: Annotated[
            str,
            Field(
                min_length=1,
                description="The full job id: a tool answered with it, the first line of deployments_logs names it, or a waiting job says which job holds its lock",
            ),
        ],
    ) -> schemas.Job:
        """Stop a job of the platform's worker: a deploy, a release, a sync, an import (needs app.release). Ask first. A queued job ends now; a running one answers `cancel_requested` and ends `failed` at its next checkpoint, before its next target, before a release merges, or within seconds while it follows a CI run. Work already in progress is not undone, and the CI run goes on: stop it with pipelines_cancel. A job that ended is refused."""
        return remote.cancel_job(id)
