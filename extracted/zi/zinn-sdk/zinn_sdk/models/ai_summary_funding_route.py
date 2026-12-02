from enum import StrEnum


class AiSummaryFundingRoute(StrEnum):
    BYO = "byo"
    CREDITS = "credits"
    INCLUDED = "included"
    MIXED = "mixed"
    NONE = "none"

    def __str__(self) -> str:
        return str(self.value)
