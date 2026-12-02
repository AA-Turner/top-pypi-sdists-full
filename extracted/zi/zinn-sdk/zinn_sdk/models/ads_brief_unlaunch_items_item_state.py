from enum import StrEnum


class AdsBriefUnlaunchItemsItemState(StrEnum):
    CANCELLED = "cancelled"
    GONE = "gone"
    IN_FLIGHT = "in_flight"
    NOT_CREATED = "not_created"
    NO_CAMPAIGN = "no_campaign"
    PAUSED = "paused"
    PAUSE_FAILED = "pause_failed"
    PAUSE_REJECTED = "pause_rejected"
    PAUSING = "pausing"
    PENDING = "pending"
    WILL_CANCEL = "will_cancel"
    WILL_PAUSE = "will_pause"

    def __str__(self) -> str:
        return str(self.value)
