from enum import StrEnum


class PartnerSiteMoveStatus(StrEnum):
    CANCELLED = "cancelled"
    FAILED = "failed"
    GOING_LIVE = "going_live"
    IMPORTED = "imported"
    IMPORTING = "importing"
    LIVE = "live"
    QUEUED = "queued"

    def __str__(self) -> str:
        return str(self.value)
