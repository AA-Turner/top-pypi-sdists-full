from enum import StrEnum


class AdsCountryCampaignBudgetFlagType0State(StrEnum):
    CEILING = "ceiling"
    FLAGGED = "flagged"
    RAISED = "raised"
    RECENT = "recent"
    SUGGESTED = "suggested"

    def __str__(self) -> str:
        return str(self.value)
