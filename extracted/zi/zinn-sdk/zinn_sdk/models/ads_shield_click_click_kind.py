from enum import StrEnum


class AdsShieldClickClickKind(StrEnum):
    EPIK = "epik"
    FBCLID = "fbclid"
    GCLID = "gclid"
    LI_FAT_ID = "li_fat_id"
    MSCLKID = "msclkid"
    TTCLID = "ttclid"
    TWCLID = "twclid"

    def __str__(self) -> str:
        return str(self.value)
