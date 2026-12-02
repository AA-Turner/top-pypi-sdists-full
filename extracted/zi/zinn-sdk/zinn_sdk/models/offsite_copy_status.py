from enum import StrEnum


class OffsiteCopyStatus(StrEnum):
    FAILED = "failed"
    PENDING = "pending"
    PURGED = "purged"
    STORED = "stored"

    def __str__(self) -> str:
        return str(self.value)
