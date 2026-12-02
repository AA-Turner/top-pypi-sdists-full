from enum import StrEnum


class GetRivalGapBriefOpen(StrEnum):
    VALUE_0 = "0"
    VALUE_1 = "1"

    def __str__(self) -> str:
        return str(self.value)
