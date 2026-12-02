from enum import StrEnum


class EmailMarketingSenderManagedType0DataLocation(StrEnum):
    EU = "eu"
    GLOBAL = "global"

    def __str__(self) -> str:
        return str(self.value)
