from enum import StrEnum


class ListAdminComputeServersManagement(StrEnum):
    BARE = "bare"
    PANEL = "panel"

    def __str__(self) -> str:
        return str(self.value)
