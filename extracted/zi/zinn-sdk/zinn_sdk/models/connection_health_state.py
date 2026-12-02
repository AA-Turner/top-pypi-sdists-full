from enum import StrEnum


class ConnectionHealthState(StrEnum):
    BROKEN = "broken"
    OK = "ok"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
