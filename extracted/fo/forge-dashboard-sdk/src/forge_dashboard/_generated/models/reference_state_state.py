from enum import StrEnum

class ReferenceStateState(StrEnum):
    CLOSED = "closed"
    MERGED = "merged"
    OPEN = "open"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
