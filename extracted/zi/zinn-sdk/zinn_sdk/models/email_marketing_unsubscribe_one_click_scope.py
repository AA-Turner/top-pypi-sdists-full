from enum import StrEnum


class EmailMarketingUnsubscribeOneClickScope(StrEnum):
    ALL = "all"

    def __str__(self) -> str:
        return str(self.value)
