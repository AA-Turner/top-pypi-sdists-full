from enum import StrEnum


class EmailMarketingCampaignZerobounceMode(StrEnum):
    INVALID = "invalid"
    OFF = "off"
    RISKY = "risky"

    def __str__(self) -> str:
        return str(self.value)
