from enum import StrEnum


class AdsScoreRowSource(StrEnum):
    CHANGE = "change"
    FINDING = "finding"

    def __str__(self) -> str:
        return str(self.value)
