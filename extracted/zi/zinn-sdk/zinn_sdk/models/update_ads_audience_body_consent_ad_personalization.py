from enum import StrEnum


class UpdateAdsAudienceBodyConsentAdPersonalization(StrEnum):
    DENIED = "DENIED"
    GRANTED = "GRANTED"

    def __str__(self) -> str:
        return str(self.value)
