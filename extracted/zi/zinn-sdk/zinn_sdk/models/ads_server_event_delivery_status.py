from enum import StrEnum


class AdsServerEventDeliveryStatus(StrEnum):
    FAILED = "failed"
    NOT_SENT = "not_sent"
    PENDING = "pending"
    SKIPPED = "skipped"
    UPLOADED = "uploaded"
    WAITING = "waiting"

    def __str__(self) -> str:
        return str(self.value)
