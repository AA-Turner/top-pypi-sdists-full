from enum import StrEnum


class AdsServerEventInConsent(StrEnum):
    DENIED = "DENIED"
    GRANTED = "GRANTED"
    UNSPECIFIED = "UNSPECIFIED"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
