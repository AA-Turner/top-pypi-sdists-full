from enum import StrEnum


class AdsStockProductHeldItemLevel(StrEnum):
    AD = "ad"
    AD_GROUP = "ad_group"

    def __str__(self) -> str:
        return str(self.value)
