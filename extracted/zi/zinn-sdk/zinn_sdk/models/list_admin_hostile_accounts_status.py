from enum import StrEnum


class ListAdminHostileAccountsStatus(StrEnum):
    CONTAINED = "contained"
    DISMISSED = "dismissed"
    FLAGGED = "flagged"
    OPEN = "open"
    RELEASED = "released"

    def __str__(self) -> str:
        return str(self.value)
