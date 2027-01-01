"""What the platform offers and which version it runs."""

from __future__ import annotations

from action_platform.remote.resources.base import (
    Resource,
    _as,
)
from action_platform.remote.schemas import (
    Matrix,
    Version,
)


class MatrixAPI(Resource):
    def matrix(self, organization: str | None = None) -> Matrix:
        return _as(Matrix, self._call("GET", "matrix", None, organization))

    def version(self) -> Version:
        return _as(Version, self._call("GET", "version"))

    def template_prompt(
        self,
        type_: str,
        template: str,
        stack: str = "",
        organization: str | None = None,
    ) -> str:
        body = self._call(
            "GET",
            "templates/prompt",
            None,
            organization,
            type=type_,
            template=template,
            stack=stack,
        )

        return str((body or {}).get("markdown", ""))
