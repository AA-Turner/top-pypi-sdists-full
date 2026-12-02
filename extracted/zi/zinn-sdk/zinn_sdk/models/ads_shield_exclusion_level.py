from enum import StrEnum


class AdsShieldExclusionLevel(StrEnum):
    ACCOUNT = "account"
    CAMPAIGN = "campaign"

    def __str__(self) -> str:
        return str(self.value)
