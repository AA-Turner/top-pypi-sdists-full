# Python internals
from enum import StrEnum


class ListConfigurationsSortType0Item(StrEnum):
    CREATED_AT = "created_at"
    VERSION = "version"

    def __str__(self) -> str:
        return str(self.value)
