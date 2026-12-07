from enum import StrEnum


class ListingSyncWriteResultReason(StrEnum):
    SOLD = "sold"
    STALE = "stale"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
