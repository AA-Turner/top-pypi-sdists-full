from enum import StrEnum


class AdsAuditRunSummaryPlacementsStatus(StrEnum):
    CHECKED = "checked"
    ERROR = "error"
    GUARD = "guard"
    UNAVAILABLE = "unavailable"

    def __str__(self) -> str:
        return str(self.value)
