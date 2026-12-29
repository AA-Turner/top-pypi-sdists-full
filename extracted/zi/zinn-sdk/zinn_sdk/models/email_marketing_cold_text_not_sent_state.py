from enum import StrEnum


class EmailMarketingColdTextNotSentState(StrEnum):
    REFUSED = "refused"
    UNKNOWN = "unknown"

    def __str__(self) -> str:
        return str(self.value)
