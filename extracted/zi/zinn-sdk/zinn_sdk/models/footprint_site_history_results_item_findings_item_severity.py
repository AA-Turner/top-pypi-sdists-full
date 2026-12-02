from enum import StrEnum


class FootprintSiteHistoryResultsItemFindingsItemSeverity(StrEnum):
    CRITICAL = "critical"
    GOOD = "good"
    HIGH = "high"
    INFO = "info"
    LOW = "low"
    MEDIUM = "medium"

    def __str__(self) -> str:
        return str(self.value)
