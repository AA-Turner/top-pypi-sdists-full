from enum import StrEnum


class AdsScoreRowVerdict(StrEnum):
    BETTER = "better"
    GONE = "gone"
    NO_DATA = "no_data"
    PENDING = "pending"
    SAME = "same"
    WORSE = "worse"

    def __str__(self) -> str:
        return str(self.value)
