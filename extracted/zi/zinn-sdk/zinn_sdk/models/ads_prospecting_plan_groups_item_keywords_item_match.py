from enum import StrEnum


class AdsProspectingPlanGroupsItemKeywordsItemMatch(StrEnum):
    EXACT = "EXACT"
    PHRASE = "PHRASE"

    def __str__(self) -> str:
        return str(self.value)
