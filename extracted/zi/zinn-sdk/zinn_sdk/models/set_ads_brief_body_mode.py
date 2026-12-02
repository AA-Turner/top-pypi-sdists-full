from enum import StrEnum


class SetAdsBriefBodyMode(StrEnum):
    AUTO = "auto"
    SUGGEST = "suggest"

    def __str__(self) -> str:
        return str(self.value)
