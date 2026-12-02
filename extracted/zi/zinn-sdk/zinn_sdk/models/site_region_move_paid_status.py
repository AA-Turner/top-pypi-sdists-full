from enum import StrEnum


class SiteRegionMovePaidStatus(StrEnum):
    PAID = "paid"

    def __str__(self) -> str:
        return str(self.value)
