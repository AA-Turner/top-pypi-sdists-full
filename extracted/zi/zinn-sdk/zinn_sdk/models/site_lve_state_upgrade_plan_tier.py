from enum import StrEnum


class SiteLveStateUpgradePlanTier(StrEnum):
    BUSINESS = "business"
    GROWTH = "growth"
    POWER = "power"
    SCALE = "scale"
    STARTER = "starter"

    def __str__(self) -> str:
        return str(self.value)
