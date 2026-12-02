from enum import StrEnum


class AdsServerEventClickIdsItem(StrEnum):
    FBCLID = "fbclid"
    GBRAID = "gbraid"
    GCLID = "gclid"
    MSCLKID = "msclkid"
    TWCLID = "twclid"
    WBRAID = "wbraid"

    def __str__(self) -> str:
        return str(self.value)
