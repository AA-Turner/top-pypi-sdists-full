"""One action on several apps: merge a pull request of each, release each, deploy each."""

from __future__ import annotations

from typing import Any

from action_platform.remote.resources.base import Resource, _as
from action_platform.remote.schemas import BulkAnswer


class BulkAPI(Resource):
    def bulk_merge(
        self, pull_requests: list[dict[str, Any]], dry_run: bool = True
    ) -> BulkAnswer:
        """`pull_requests` is `[{app, number}]`, one per app."""
        return _as(
            BulkAnswer,
            self._call(
                "POST",
                "bulk/merge",
                {"pull_requests": pull_requests, "dry_run": dry_run},
            ),
        )

    def bulk_release(
        self,
        apps: list[str],
        project: str | None = None,
        level: str = "patch",
        branch: str | None = None,
        dry_run: bool = True,
        organization: str | None = None,
    ) -> BulkAnswer:
        """Each of `apps`, or every active app of `project`."""
        return _as(
            BulkAnswer,
            self._call(
                "POST",
                "bulk/release",
                {
                    "apps": apps,
                    "project": project,
                    "level": level,
                    "branch": branch,
                    "dry_run": dry_run,
                },
                organization,
            ),
        )

    def bulk_deploy(
        self,
        deployments: list[dict[str, Any]],
        scope: str,
        reason: str | None = None,
        dry_run: bool = True,
    ) -> BulkAnswer:
        """`deployments` is `[{app, version}]`, one per app."""
        return _as(
            BulkAnswer,
            self._call(
                "POST",
                "bulk/deploy",
                {
                    "deployments": deployments,
                    "scope": scope,
                    "reason": reason,
                    "dry_run": dry_run,
                },
            ),
        )
