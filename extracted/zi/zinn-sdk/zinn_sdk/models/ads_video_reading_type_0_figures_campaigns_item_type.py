from enum import StrEnum


class AdsVideoReadingType0FiguresCampaignsItemType(StrEnum):
    DEMAND_GEN = "DEMAND_GEN"
    VIDEO = "VIDEO"

    def __str__(self) -> str:
        return str(self.value)
