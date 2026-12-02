from enum import StrEnum


class FootprintSiteHistoryResultsItemSource(StrEnum):
    AUTO = "auto"
    MANUAL = "manual"

    def __str__(self) -> str:
        return str(self.value)
