from enum import StrEnum


class EmailMarketingSenderDnsChangeAction(StrEnum):
    CREATE = "create"
    REPLACE = "replace"

    def __str__(self) -> str:
        return str(self.value)
