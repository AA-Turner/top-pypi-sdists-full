from enum import StrEnum


class StoreSupportTicketState(StrEnum):
    ANSWERED = "answered"
    CLOSED = "closed"
    WAITING_ON_US = "waiting_on_us"
    WAITING_ON_YOU = "waiting_on_you"

    def __str__(self) -> str:
        return str(self.value)
