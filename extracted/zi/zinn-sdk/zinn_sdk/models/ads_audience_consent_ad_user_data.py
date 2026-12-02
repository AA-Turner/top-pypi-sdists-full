from enum import StrEnum


class AdsAudienceConsentAdUserData(StrEnum):
    DENIED = "DENIED"
    GRANTED = "GRANTED"
    UNSPECIFIED = "UNSPECIFIED"

    def __str__(self) -> str:
        return str(self.value)
