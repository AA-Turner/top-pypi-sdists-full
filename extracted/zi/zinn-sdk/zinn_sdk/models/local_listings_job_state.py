from enum import StrEnum


class LocalListingsJobState(StrEnum):
    AWAITING_DETAILS = "awaiting_details"
    DETAILS_RECEIVED = "details_received"
    HELD = "held"
    LIVE = "live"
    ORDERED = "ordered"

    def __str__(self) -> str:
        return str(self.value)
