from enum import StrEnum


class AdsGeoHoldoutReason(StrEnum):
    ENDEDEARLY = "endedEarly"
    NOSIGNAL = "noSignal"
    TOOFEWSALES = "tooFewSales"
    UNDERPOWERED = "underpowered"
    VALUE_0 = ""

    def __str__(self) -> str:
        return str(self.value)
