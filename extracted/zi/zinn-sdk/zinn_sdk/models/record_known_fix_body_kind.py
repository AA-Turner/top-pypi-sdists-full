from enum import StrEnum


class RecordKnownFixBodyKind(StrEnum):
    FIXED = "fixed"
    NOISE = "noise"

    def __str__(self) -> str:
        return str(self.value)
