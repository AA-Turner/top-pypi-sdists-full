from enum import StrEnum


class ListAdminCdnSuspensionsState(StrEnum):
    CLEARED = "cleared"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
