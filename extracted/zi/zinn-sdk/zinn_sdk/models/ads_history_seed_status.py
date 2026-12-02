from enum import StrEnum


class AdsHistorySeedStatus(StrEnum):
    NOCAMPAIGNS = "noCampaigns"
    NOTHINGTOCHANGE = "nothingToChange"
    PROPOSED = "proposed"

    def __str__(self) -> str:
        return str(self.value)
