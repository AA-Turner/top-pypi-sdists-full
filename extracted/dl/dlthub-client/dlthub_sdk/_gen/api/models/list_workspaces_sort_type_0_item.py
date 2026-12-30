# Python internals
from enum import StrEnum


class ListWorkspacesSortType0Item(StrEnum):
    CREATED_AT = "created_at"
    NAME = "name"

    def __str__(self) -> str:
        return str(self.value)
