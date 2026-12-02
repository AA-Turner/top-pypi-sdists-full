from enum import StrEnum


class ExtraPurchaseArrearsState(StrEnum):
    FROZEN = "frozen"
    GRACE = "grace"

    def __str__(self) -> str:
        return str(self.value)
