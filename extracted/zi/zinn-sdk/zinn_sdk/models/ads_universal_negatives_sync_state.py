from enum import StrEnum


class AdsUniversalNegativesSyncState(StrEnum):
    ERROR = "error"
    FULL = "full"
    PLANNED = "planned"
    REFUSED = "refused"
    SYNCED = "synced"
    WAITING_APPROVAL = "waiting_approval"

    def __str__(self) -> str:
        return str(self.value)
