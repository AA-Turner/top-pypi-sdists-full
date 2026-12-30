# Python internals
from enum import StrEnum


class RunPackageEntryPointAutoRefreshPipelineModeType0(StrEnum):
    DROP_DATA = "drop_data"
    DROP_RESOURCES = "drop_resources"
    DROP_SOURCES = "drop_sources"

    def __str__(self) -> str:
        return str(self.value)
