from enum import StrEnum


class ConnectedServerChecksAdditionalProperty(StrEnum):
    FAILED = "failed"
    OK = "ok"
    PENDING = "pending"

    def __str__(self) -> str:
        return str(self.value)
