from enum import StrEnum


class CancelEmailChangeResponse200Status(StrEnum):
    CANCELLED = "cancelled"
    INVALID = "invalid"

    def __str__(self) -> str:
        return str(self.value)
