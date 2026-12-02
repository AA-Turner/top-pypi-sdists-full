from enum import StrEnum


class EmailMarketingSenderListManagedDefaultLocation(StrEnum):
    EU = "eu"
    GLOBAL = "global"

    def __str__(self) -> str:
        return str(self.value)
