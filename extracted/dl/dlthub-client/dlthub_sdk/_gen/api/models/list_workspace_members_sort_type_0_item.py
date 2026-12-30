# Python internals
from enum import StrEnum


class ListWorkspaceMembersSortType0Item(StrEnum):
    CREATED_AT = "created_at"
    EMAIL = "email"

    def __str__(self) -> str:
        return str(self.value)
