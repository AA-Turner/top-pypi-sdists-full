from enum import StrEnum


class CreateAdsAudienceBodyConsentAdUserData(StrEnum):
    DENIED = "DENIED"
    GRANTED = "GRANTED"

    def __str__(self) -> str:
        return str(self.value)
