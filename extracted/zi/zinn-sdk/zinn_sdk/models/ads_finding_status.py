from enum import StrEnum


class AdsFindingStatus(StrEnum):
    APPLIED = "applied"
    OPEN = "open"

    def __str__(self) -> str:
        return str(self.value)
