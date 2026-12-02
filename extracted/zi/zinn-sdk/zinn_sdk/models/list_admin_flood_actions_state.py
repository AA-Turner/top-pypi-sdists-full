from enum import StrEnum


class ListAdminFloodActionsState(StrEnum):
    ACTIVE = "active"
    LIFTED = "lifted"

    def __str__(self) -> str:
        return str(self.value)
