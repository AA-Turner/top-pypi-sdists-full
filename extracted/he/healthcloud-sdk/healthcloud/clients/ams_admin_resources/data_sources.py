"""Read-only data-source operations using the owning AMS client transport."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ...models.ams_admin import DataSource

if TYPE_CHECKING:
    from ..ams_admin import AmsAdminClient


class DataSourcesResource:
    def __init__(self, client: AmsAdminClient) -> None:
        self._client = client

    def list(self) -> list[DataSource]:
        value = self._client.get("/data-sources")
        if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
            raise ValueError("expected a list of data-source objects")
        return [DataSource.model_validate(item) for item in value]

    def get(self, data_source_id: str) -> DataSource | None:
        from ..ams_admin import _path_id

        if not isinstance(data_source_id, str):
            raise ValueError("data_source_id must be a string")
        value = self._client.get(f"/data-sources/{_path_id(data_source_id, 'data_source_id')}")
        if value is None:
            return None
        if not isinstance(value, dict):
            raise ValueError("expected a data-source object")
        return DataSource.model_validate(value)
