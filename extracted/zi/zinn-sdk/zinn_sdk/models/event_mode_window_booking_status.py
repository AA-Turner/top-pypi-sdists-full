from enum import StrEnum


class EventModeWindowBookingStatus(StrEnum):
    ACTIVE = "active"
    AWAITING_PAYMENT = "awaiting_payment"
    CANCELLED = "cancelled"
    ENDED = "ended"
    LAPSED = "lapsed"
    SCHEDULED = "scheduled"

    def __str__(self) -> str:
        return str(self.value)
