from enum import StrEnum


class AdsPaidGeoReadingType1DevicesItemDevice(StrEnum):
    CONNECTED_TV = "CONNECTED_TV"
    DESKTOP = "DESKTOP"
    MOBILE = "MOBILE"
    TABLET = "TABLET"

    def __str__(self) -> str:
        return str(self.value)
