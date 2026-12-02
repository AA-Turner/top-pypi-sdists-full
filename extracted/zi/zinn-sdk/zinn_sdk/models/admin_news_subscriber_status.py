from enum import StrEnum


class AdminNewsSubscriberStatus(StrEnum):
    CONFIRMED = "confirmed"
    PENDING = "pending"
    UNSUBSCRIBED = "unsubscribed"

    def __str__(self) -> str:
        return str(self.value)
