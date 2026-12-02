from enum import StrEnum


class AdminGoogleAdsAudienceKey(StrEnum):
    ACTIVE = "active"
    LAPSED = "lapsed"
    PAYING = "paying"

    def __str__(self) -> str:
        return str(self.value)
