from enum import StrEnum


class AdsAnalyticsImpactWasteItemsItemKind(StrEnum):
    POOR_KEYWORD = "poor_keyword"
    WASTE_TERM = "waste_term"

    def __str__(self) -> str:
        return str(self.value)
