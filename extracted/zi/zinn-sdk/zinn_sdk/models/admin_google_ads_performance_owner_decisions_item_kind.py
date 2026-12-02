from enum import StrEnum


class AdminGoogleAdsPerformanceOwnerDecisionsItemKind(StrEnum):
    BUDGET = "budget"
    TEST = "test"

    def __str__(self) -> str:
        return str(self.value)
