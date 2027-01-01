from enum import StrEnum


class TemporarilyUnavailableError(StrEnum):
    TEMPORARILY_UNAVAILABLE = "temporarily_unavailable"

    def __str__(self) -> str:
        return str(self.value)
