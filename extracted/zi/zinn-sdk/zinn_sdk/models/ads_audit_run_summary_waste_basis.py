from enum import StrEnum


class AdsAuditRunSummaryWasteBasis(StrEnum):
    KEYWORD = "keyword"
    SEARCH_TERM = "search_term"

    def __str__(self) -> str:
        return str(self.value)
