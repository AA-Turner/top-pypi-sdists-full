from enum import StrEnum


class ConversionSendStatus(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    SENT = "sent"
    SKIPPED = "skipped"
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
