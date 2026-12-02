from enum import StrEnum


class AdsBriefBriefType0Mode(StrEnum):
    AUTO = "auto"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
