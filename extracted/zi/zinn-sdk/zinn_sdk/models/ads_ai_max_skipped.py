from enum import StrEnum


class AdsAiMaxSkipped(StrEnum):
    NOTINGOODSTANDING = "notInGoodStanding"
    READREFUSED = "readRefused"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
