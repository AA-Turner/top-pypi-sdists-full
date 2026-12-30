# Python internals
from enum import StrEnum


class WorkspaceMembershipRole(StrEnum):
    DEVELOPER = "developer"
    OWNER = "owner"
    VIEWER = "viewer"

    def __str__(self) -> str:
        return str(self.value)
