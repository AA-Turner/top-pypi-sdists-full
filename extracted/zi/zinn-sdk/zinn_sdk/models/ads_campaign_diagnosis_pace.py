from enum import StrEnum


class AdsCampaignDiagnosisPace(StrEnum):
    NO_BUDGET = "no_budget"
    ON_TRACK = "on_track"
    OVER = "over"
    SHARED = "shared"
    UNDER = "under"

    def __str__(self) -> str:
        return str(self.value)
