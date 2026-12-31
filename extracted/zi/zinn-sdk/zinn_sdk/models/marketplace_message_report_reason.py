from enum import StrEnum


class MarketplaceMessageReportReason(StrEnum):
    ABUSE = "abuse"
    ILLEGAL = "illegal"
    OTHER = "other"
    SCAM = "scam"
    SEXUAL = "sexual"
    SPAM = "spam"

    def __str__(self) -> str:
        return str(self.value)
