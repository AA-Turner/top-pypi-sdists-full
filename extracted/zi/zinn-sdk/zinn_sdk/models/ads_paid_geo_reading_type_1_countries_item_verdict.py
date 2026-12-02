from enum import StrEnum


class AdsPaidGeoReadingType1CountriesItemVerdict(StrEnum):
    BELOWSHARE = "belowShare"
    CAMPAIGN = "campaign"
    EXCLUDED = "excluded"
    LEARNING = "learning"
    OWNCAMPAIGN = "ownCampaign"

    def __str__(self) -> str:
        return str(self.value)
