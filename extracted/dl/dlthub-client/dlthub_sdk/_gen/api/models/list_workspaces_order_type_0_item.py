# Python internals
from enum import StrEnum


class ListWorkspacesOrderType0Item(StrEnum):
    ASC = "asc"
    DESC = "desc"

    def __str__(self) -> str:
        return str(self.value)
