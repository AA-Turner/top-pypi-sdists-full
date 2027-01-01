"""An app's databases: enabled, listed a page at a time, read, created and deleted."""

from __future__ import annotations

from typing import Any

from action_platform.core.exception import ActionPlatformError
from action_platform.remote.resources.base import Resource, _as, _segment
from action_platform.remote.schemas import (
    AppServiceRow,
    DatabaseConnections,
    DatabaseOptions,
    DatabaseRow,
    Databases,
)


class DatabasesAPI(Resource):
    def enable_databases(self, project_id: str, app_id: str) -> AppServiceRow:
        return _as(
            AppServiceRow,
            self._call(
                "PUT",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database",
                {},
            ),
        )

    def databases(
        self, project_id: str, app_id: str, page: int = 1, per: int = 25
    ) -> Databases:
        return _as(
            Databases,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database",
                None,
                page=page,
                per=per,
            ),
        )

    def get_database(
        self, project_id: str, app_id: str, database_id: str
    ) -> DatabaseRow:
        return _as(
            DatabaseRow,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database/{_segment(database_id)}",
            ),
        )

    def find_database(self, project_id: str, app_id: str, ref: str) -> DatabaseRow:
        """The app's database whose id, name or scope is `ref`."""
        rows: list[DatabaseRow] = []
        page = 1

        while True:
            found = self.databases(project_id, app_id, page, 100)
            rows += found.items

            if page * found.per >= found.total:
                break

            page += 1

        for field in ("id", "name", "scope"):
            for row in rows:
                if getattr(row, field) == ref:
                    return row

        raise ActionPlatformError(f"no database {ref} in this app")

    def create_database(
        self,
        project_id: str,
        app_id: str,
        scope: str,
        connection_id: str | None = None,
        access: str | None = None,
        options: dict[str, str] | None = None,
    ) -> DatabaseRow:
        body: dict[str, Any] = {"scope": scope}

        if connection_id is not None:
            body["connection_id"] = connection_id

        if access is not None:
            body["access"] = access

        if options:
            body["options"] = options

        return _as(
            DatabaseRow,
            self._call(
                "POST",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database",
                body,
            ),
        )

    def delete_database(
        self, project_id: str, app_id: str, database_id: str, confirm: str
    ) -> None:
        self._call(
            "DELETE",
            f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database/{_segment(database_id)}",
            confirm=confirm,
        )

    def database_providers(
        self, project_id: str, app_id: str, page: int = 1, per: int = 100
    ) -> DatabaseOptions:
        return _as(
            DatabaseOptions,
            self._call(
                "GET",
                f"projects/{_segment(project_id)}/apps/{_segment(app_id)}/services/database/providers",
                None,
                page=page,
                per=per,
            ),
        )

    def database_connections(
        self, organization: str | None = None
    ) -> DatabaseConnections:
        return _as(
            DatabaseConnections,
            self._call("GET", "services/database/connections", None, organization),
        )
