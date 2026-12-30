# Python internals
from enum import StrEnum


class ListWorkspaceMembersOrderType0Item(StrEnum):
    ASC = "asc"
    DESC = "desc"

    def __str__(self) -> str:
        return str(self.value)
