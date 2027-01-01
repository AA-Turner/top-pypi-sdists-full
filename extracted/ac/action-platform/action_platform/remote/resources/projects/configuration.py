"""An app's configuration: read, change, clouds, services, commits."""

from __future__ import annotations

from typing import Any

from action_platform.remote.resources.base import (
    Resource,
    _as,
    in_session,
)
from action_platform.remote.schemas import (
    Committed,
    Configuration,
    ConfigurationChanged,
)


class ConfigurationAPI(Resource):
    def configuration(self, id: str) -> Configuration:
        """What the platform keeps for the app, by table."""
        return _as(
            Configuration, self._call("GET", f"projects/-/apps/{id}/configuration")
        )

    def configure(
        self, id: str, tables: dict[str, dict[str, Any] | None]
    ) -> Configuration:
        """Replace each table named in `tables` whole, None removing it; the others stay."""
        return _as(
            Configuration,
            self._call(
                "PATCH", f"projects/-/apps/{id}/configuration", {"tables": tables}
            ),
        )

    def set_cloud(
        self, id: str, target: str, source: str | None = None
    ) -> ConfigurationChanged:
        return _as(
            ConfigurationChanged,
            self._call(
                "PUT",
                f"projects/-/apps/{id}/cloud",
                {"target": target, "source": source},
            ),
        )

    def add_service(
        self,
        id: str,
        name: str,
        provider: str | None = None,
        source: str | None = None,
    ) -> ConfigurationChanged:
        return _as(
            ConfigurationChanged,
            self._call(
                "POST",
                f"projects/-/apps/{id}/services",
                {"name": name, "provider": provider, "source": source},
            ),
        )

    def commit(
        self,
        id: str,
        message: str,
        push: bool = False,
        branch: dict | None = None,
        pull_request: bool = False,
        session_id: str | None = None,
    ) -> Committed:
        return _as(
            Committed,
            self._call(
                "POST",
                f"projects/-/apps/{id}/commit",
                in_session(
                    {
                        "message": message,
                        "push": push,
                        "branch": branch,
                        "pull_request": pull_request,
                    },
                    session_id,
                ),
            ),
        )
