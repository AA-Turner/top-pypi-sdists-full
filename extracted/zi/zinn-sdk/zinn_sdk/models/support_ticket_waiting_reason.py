from enum import StrEnum


class SupportTicketWaitingReason(StrEnum):
    HANDED = "handed"
    UNANSWERED = "unanswered"

    def __str__(self) -> str:
        return str(self.value)
