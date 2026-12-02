from enum import StrEnum


class AdsAdActionRequestLevel(StrEnum):
    AD = "ad"
    AD_GROUP = "ad_group"
    CAMPAIGN = "campaign"

    def __str__(self) -> str:
        return str(self.value)
