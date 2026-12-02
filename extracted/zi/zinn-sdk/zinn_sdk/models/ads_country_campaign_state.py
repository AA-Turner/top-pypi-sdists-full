from enum import StrEnum


class AdsCountryCampaignState(StrEnum):
    HELD = "held"
    LIMITED = "limited"
    NEW = "new"
    NOT_SHOWING = "not_showing"
    SHOWING = "showing"

    def __str__(self) -> str:
        return str(self.value)
