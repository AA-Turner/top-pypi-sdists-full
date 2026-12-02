from enum import StrEnum


class FootprintRunSummarySource(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
