from enum import StrEnum


class AdsAskFactKind(StrEnum):
    ACCOUNT = "account"
    CAMPAIGN = "campaign"
    DAY = "day"
    FINDINGS = "findings"
    KEYWORD = "keyword"
    PENDING = "pending"
    SEARCH_TERM = "search_term"

    def __str__(self) -> str:
        return str(self.value)
