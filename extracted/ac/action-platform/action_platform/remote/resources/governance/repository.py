"""The repository of an app on its code host: visibility, description, homepage and topics."""

from __future__ import annotations

from typing import Any

from action_platform.remote.resources.base import (
    Resource,
    _as,
    _or_held,
    _segment,
)
from action_platform.remote.schemas import (
    ApprovalHeld,
    Repository,
    RepositoryUpdated,
)


class RepositoryAPI(Resource):
    def repository(
        self, project_id: str, app_id: str, organization: str | None = None
    ) -> Repository:
        return _as(
            Repository,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/repository",
                None,
                organization,
            ),
        )

    def update_repository(
        self,
        project_id: str,
        app_id: str,
        changes: dict[str, Any],
        confirm: str = "",
        dry_run: bool = True,
        organization: str | None = None,
    ) -> RepositoryUpdated | ApprovalHeld:
        """`changes` names visibility, description, homepage and topics; what is None stays."""
        body = {name: value for name, value in changes.items() if value is not None}

        return _or_held(
            RepositoryUpdated,
            self._call(
                "PATCH",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/repository",
                {**body, "confirm": confirm, "dry_run": dry_run},
                organization,
            ),
        )
