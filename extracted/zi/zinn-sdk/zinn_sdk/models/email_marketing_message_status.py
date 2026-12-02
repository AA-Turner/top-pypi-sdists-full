from enum import StrEnum


class EmailMarketingMessageStatus(StrEnum):
    REFUNDED = "refunded"
    RESERVED = "reserved"
    SENT = "sent"

    def __str__(self) -> str:
        return str(self.value)
