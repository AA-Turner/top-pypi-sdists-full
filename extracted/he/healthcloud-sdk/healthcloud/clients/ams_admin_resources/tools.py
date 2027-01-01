"""Read-only tool operations using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import Tool

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class ToolsResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[Tool]:
        value = self._client.get("/tools")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of tool objects")
        return [Tool.model_validate(item) for item in value]

    def get(self, tool_id: str) -> Tool:
        from ..ams_admin import _path_id

        value = self._client.get(f"/tools/{_path_id(tool_id, 'tool_id')}")
        if not isinstance(value, dict):
            raise ValueError("expected a tool object")
        return Tool.model_validate(value)
