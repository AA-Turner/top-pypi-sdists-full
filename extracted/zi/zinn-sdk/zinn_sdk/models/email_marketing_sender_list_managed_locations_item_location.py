from enum import StrEnum


class EmailMarketingSenderListManagedLocationsItemLocation(StrEnum):
    EU = "eu"
    GLOBAL = "global"

    def __str__(self) -> str:
        return str(self.value)
