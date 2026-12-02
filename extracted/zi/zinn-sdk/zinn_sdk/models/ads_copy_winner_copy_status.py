from enum import StrEnum


class AdsCopyWinnerCopyStatus(StrEnum):
    APPROVED = "approved"
    PROPOSED = "proposed"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
