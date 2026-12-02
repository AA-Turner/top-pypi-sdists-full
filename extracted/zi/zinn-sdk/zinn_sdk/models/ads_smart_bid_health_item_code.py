from enum import StrEnum


class AdsSmartBidHealthItemCode(StrEnum):
    DEDUPE = "dedupe"
    DUPLICATE_PRIMARY = "duplicate_primary"
    ENHANCED = "enhanced"
    FREE_PRIMARY = "free_primary"
    PRIMARY_7D = "primary_7d"
    TRACKING = "tracking"
    TRACKING_REASON = "tracking_reason"
    UPLOADS = "uploads"

    def __str__(self) -> str:
        return str(self.value)
