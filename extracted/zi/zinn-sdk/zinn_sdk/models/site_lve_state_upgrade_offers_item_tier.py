from enum import StrEnum


class SiteLveStateUpgradeOffersItemTier(StrEnum):
    BUSINESS = "business"
    GROWTH = "growth"
    POWER = "power"
    SCALE = "scale"

    def __str__(self) -> str:
        return str(self.value)
