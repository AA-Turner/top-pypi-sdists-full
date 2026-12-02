from enum import StrEnum


class AdsPaidGeoReadingType1DevicesItemVerdict(StrEnum):
    DEVICEEXCLUDED = "deviceExcluded"
    DOWN = "down"
    HOLD = "hold"
    LEARNING = "learning"
    UP = "up"

    def __str__(self) -> str:
        return str(self.value)
